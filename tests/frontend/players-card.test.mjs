// The players card in a browser DOM: profiles, head-to-head records, recent matches and escaping.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, DEVICE, TODAY, loadCards, makeHass, mount, settle, text, update, window } from "./dom.mjs";

await loadCards();

const ALEX = {
  name: "Alex",
  legs_played: 20,
  legs_won: 12,
  matches_played: 5,
  matches_won: 3,
  average: 61.25,
  first_9_average: 70.1,
  checkout_rate: 31.3,
  mpr: 2.4,
  highest_visit: 140,
  highest_checkout: 121,
  best_mpr: 3.1,
  fewest_darts: { 501: 18, 301: 12 },
};
const LEA = { name: "Lea", legs_played: 8, legs_won: 3, matches_played: 2, matches_won: 1 };
const profiles = (...players) => ({
  "sensor.player_profiles": { state: String(players.length), attributes: { players } },
});
const lastMatch = (attributes) => ({
  "sensor.last_match": {
    state: "2026-09-26T20:00:00+00:00",
    attributes: { game: "killer", winner: null, matches: [], head_to_head: [], ...attributes },
  },
});
// Matches as the integration keeps them: the format, the winner, and every
// player's legs of the final set, sets and legs of the whole match.
const MATCHES = [
  {
    ended: "2026-09-26T20:00:00+00:00",
    game: "killer",
    legs_to_win: 1,
    sets_to_win: 1,
    winner: 2,
    players: [
      { name: "Alex", legs: 0, sets: 0, match_legs: 0, points: 0 },
      { name: null, legs: 1, sets: 1, match_legs: 1, points: 0 },
    ],
  },
  {
    ended: "later",
    game: 501,
    legs_to_win: 3,
    sets_to_win: 1,
    winner: 1,
    players: [
      { name: "Lea", legs: 3, sets: 1, match_legs: 3, average: 61.2 },
      { name: "Alex", legs: 2, sets: 0, match_legs: 2, average: 58.3 },
    ],
  },
  {
    ended: "2026-09-25T19:00:00+00:00",
    game: "cricket",
    legs_to_win: 2,
    sets_to_win: 2,
    winner: 2,
    players: [
      { name: "Alex", legs: 1, sets: 1, match_legs: 3, mpr: 2.1 },
      { name: "Sam", legs: 2, sets: 2, match_legs: 4, mpr: 2.4 },
    ],
  },
  // Up to version 1.5, the winner lost the legs of the deciding set again.
  {
    ended: "2026-09-24T19:00:00+00:00",
    game: 301,
    legs_to_win: 3,
    sets_to_win: 1,
    winner: 1,
    players: [
      { name: "Lea", legs: 0, sets: 1 },
      { name: "Alex", legs: 2, sets: 0 },
      { name: "Kim" },
    ],
  },
  { ended: "2026-09-23T19:00:00+00:00", game: null, winner: null, players: [] },
];
const setup = (states, config = {}, options = {}) => {
  const hass = makeHass({ states, ...options });
  return { hass, card: mount("homedarts-players-card", hass, config) };
};
const rows = (profile) =>
  [...profile.querySelectorAll("dt")].map((term) => [term.textContent, term.nextElementSibling.textContent]);

// The rows of the table that has up to four players side by side: the label, then a cell for each.
const compared = (card) =>
  $$(card, ".compare tbody tr").map((row) => [...row.children].map((cell) => cell.textContent.replace(" (best)", "*")));

test("a player alone has a tile with every statistic and best", () => {
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) });
  assert.equal(text(card, ".title"), "Players");
  assert.equal(text(card, ".count"), "1");
  assert.equal($(card, ".empty").hidden, true);
  const [alex] = $$(card, ".profile");
  assert.equal(alex.querySelector(".profile-name").textContent, "Alex");
  assert.equal(alex.querySelector(".muted").textContent, "Legs 12/20 · Matches 3/5");
  assert.deepEqual(rows(alex), [
    ["3-dart avg.", "61.3"],
    ["First 9", "70.1"],
    ["Checkout", "31.3%"],
    ["MPR", "2.40"],
    ["Best MPR", "3.10"],
    ["Highest visit", "140"],
    ["Highest checkout", "121"],
    ["Best 301", "12 darts"],
    ["Best 501", "18 darts"],
  ]);
  assert.equal(card.getCardSize(), 6);
});

test("up to four players stand side by side, with the best of every row marked", () => {
  const sam = { ...ALEX, name: "Sam", average: 48.2, highest_visit: 180, fewest_darts: { 501: 15 } };
  const { card } = setup({ ...profiles(ALEX, sam, LEA), ...lastMatch({}) });
  assert.deepEqual(
    $$(card, ".compare thead th .profile-name").map((name) => name.textContent),
    ["Alex", "Sam", "Lea"]
  );
  assert.deepEqual(compared(card), [
    ["Legs", "12/20", "12/20", "3/8"],
    ["Matches", "3/5", "3/5", "1/2"],
    ["3-dart avg.", "61.3*", "48.2", "–"],
    // Where nobody is ahead, nothing is marked.
    ["First 9", "70.1", "70.1", "–"],
    ["Checkout", "31.3%", "31.3%", "–"],
    ["MPR", "2.40", "2.40", "–"],
    ["Best MPR", "3.10", "3.10", "–"],
    ["Highest visit", "140", "180*", "–"],
    ["Highest checkout", "121", "121", "–"],
    ["Best 301", "12 darts", "–", "–"],
    // The fewest darts are the best leg.
    ["Best 501", "18 darts", "15 darts*", "–"],
  ]);
  assert.equal($$(card, ".compare td.best").length, 3);
  // Five players are too many columns for a phone.
  const five = setup({ ...profiles(ALEX, sam, LEA, { name: "Kim" }, { name: "Robin" }), ...lastMatch({}) }).card;
  assert.equal($(five, ".compare"), null);
  assert.equal($$(five, ".profile").length, 5);
});

test("a player's rating shows first, whole, once a match has moved it", () => {
  const rated = { ...ALEX, rating: 1036.6, rated_matches: 5 };
  const { card } = setup({ ...profiles(rated), ...lastMatch({}) });
  assert.deepEqual(rows($(card, ".profile"))[0], ["Rating", "1,037"]);
  const both = setup({ ...profiles(rated, LEA), ...lastMatch({}) }).card;
  assert.deepEqual(compared(both)[2], ["Rating", "1,037", "–"]);
  // A number that nobody has yet gets no row.
  const none = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }).card;
  assert.equal(compared(none).some(([name]) => name === "Rating"), false);
});

test("head-to-head records show the wins and the balance between two players", () => {
  const { hass, card } = setup({
    ...profiles(ALEX, LEA),
    ...lastMatch({ head_to_head: [{ players: ["Alex", "Lea"], wins: [3, 1] }] }),
  });
  assert.equal($(card, ".h2h-section").hidden, false);
  const versus = $(card, ".versus");
  assert.deepEqual(
    [...versus.querySelectorAll("span")].map((part) => part.textContent),
    ["Alex", "3 : 1", "Lea"]
  );
  assert.equal(versus.querySelector(".balance i").style.width, "75%");
  card.hass = update(hass, lastMatch({ head_to_head: [{ players: ["Alex", "Lea"], wins: [0, 0] }] }));
  assert.equal($(card, ".balance i").style.width, "50%");
  card.hass = update(hass, lastMatch({}));
  assert.equal($(card, ".h2h-section").hidden, true);
});

test("recent matches show when they ended, the game and the winner in bold", () => {
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({ matches: MATCHES }) });
  assert.equal($(card, ".matches-section").hidden, false);
  const matches = $$(card, ".match");
  assert.deepEqual(
    matches.map((match) => [...match.children].map((part) => part.textContent.replace(/\s/g, " "))),
    [
      ["09/26, 8:00 PM", "Killer", "Alex 0 · Player 2 1"],
      // A first to three legs ends 3 : 2, a match of sets tells the sets.
      ["", "501", "Lea 3 · Alex 2"],
      ["09/25, 7:00 PM", "Cricket · Sets", "Alex 1 · Sam 2"],
      ["09/24, 7:00 PM", "301", "Lea 3 · Alex 2 · Kim 0"],
      ["09/23, 7:00 PM", "", ""],
    ]
  );
  assert.deepEqual(
    matches.map((match) => match.querySelector("b")?.textContent),
    ["Player 2 1", "Lea 3", "Sam 2", "Lea 3", undefined]
  );
  // Whoever began it as the third keeps the number once somebody has left.
  const [killer] = MATCHES;
  const { card: left } = setup({ ...profiles(ALEX), ...lastMatch({ matches: [{ ...killer, players: [killer.players[0], { ...killer.players[1], place: 3 }] }] }) });
  assert.equal(text(left, ".match b"), "Player 3 1");
});

test("a match of more than half a year ago shows its year instead of its time", () => {
  // The days of the matches that a card lists, for a user with this profile.
  const days = (ended, locale = {}, config = undefined) => {
    const matches = ended.map((moment) => ({ ...MATCHES[0], ended: new Date(moment).toISOString() }));
    const hass = makeHass({ states: { ...profiles(ALEX), ...lastMatch({ matches }) }, language: locale.language });
    const card = mount("homedarts-players-card", { ...hass, locale: { ...hass.locale, ...locale }, config });
    return $$(card, ".match > .muted").map((day) => day.textContent.replace(/\s/g, " "));
  };
  // Half a year ago, to the minute: up to there, a day names no other year.
  const half = TODAY - 183 * 86400000;
  assert.deepEqual(days([half, half - 60000, "2024-02-29T19:00:00Z"]), ["06/15, 12:00 PM", "06/15/2026", "02/29/2024"]);
  // The date keeps the separators of the language and the order of the profile.
  const old = ["2025-09-26T20:00:00Z"];
  const formats = ["language", "DMY", "MDY", "YMD"];
  const written = (language) => formats.map((date_format) => days(old, { language, date_format })[0]);
  assert.deepEqual(written("en"), ["09/26/2025", "26/09/2025", "09/26/2025", "2025/09/26"]);
  assert.deepEqual(written("de"), ["26.09.2025", "26.09.2025", "09.26.2025", "2025.09.26"]);
  // The year is that of the server's time zone, where the new one had begun already.
  assert.deepEqual(days(["2025-12-31T23:30:00Z"], { language: "de" }, { time_zone: "Europe/Berlin" }), ["01.01.2026"]);
});

test("without profiles the card explains how players get one", () => {
  const { hass, card } = setup({ ...profiles(), ...lastMatch({}) });
  assert.equal($(card, ".empty").hidden, false);
  assert.equal(
    text(card, ".empty"),
    "No player profiles yet. Give the players of a practice game a name, and every leg counts for them."
  );
  assert.equal(text(card, ".count"), "");
  assert.equal(text(card, ".profiles"), "");
  assert.equal($(card, ".matches-section").hidden, true);
  card.hass = update(hass, profiles(LEA));
  assert.equal($(card, ".empty").hidden, true);
  assert.equal(text(card, ".count"), "1");
});

// What the evening has brought, as the practice game says it (evening.py).
const GUESTS = [
  { key: "1", name: null, guest: 1, player: 2, legs: 2, matches: 1, highest_visit: 57 },
  { key: "2", name: "Alex", player: 1, legs: 4, matches: 2, highest_visit: 140 },
  { key: "3", name: null, bot: true, player: 3, legs: 1, matches: 1, highest_visit: null },
];
const HOUR = 3600000;
const ago = (hours) => new Date(Date.now() - hours * HOUR).toISOString();
const evening = (players, more = {}) => {
  const said = { began: ago(3), last: ago(0), legs: 7, matches: 3, players, leaders: ["2"], ...more };
  return { "sensor.practice_remaining": { state: "501", attributes: { game: 501, evening: said } } };
};
const guests = (card) =>
  $$(card, ".guests tbody tr").map((row) => [...row.querySelectorAll(".guest > span, td")].map((part) => part.textContent));

test("the evening shows who has won what, whoever leads first", () => {
  const { card, hass } = setup({ ...profiles(ALEX), ...lastMatch({}), ...evening(GUESTS) });
  assert.equal($(card, ".evening-section").hidden, false);
  assert.equal(text(card, ".evening-section .section-label"), "The evening so far");
  assert.deepEqual(guests(card), [
    ["Alex", "leads", "2", "4", "140"],
    ["Player 2", "1", "2", "57"],
    ["Bot", "1", "1", "–"],
  ]);
  assert.equal(text(card, ".evening-foot .muted"), "Played: Matches 3 · Legs 7");
  assert.deepEqual($$(card, ".guests thead th").map((head) => head.textContent), ["Won", "Highest visit", "Matches", "Legs"]);
  // A dart of the game draws nothing anew, and what a visit brought does.
  const drawn = $(card, ".guests");
  const said = hass.states["sensor.dartboard_practice_remaining"].attributes;
  card.hass = update(hass, { "sensor.practice_remaining": { state: "441", attributes: { ...said, moments: [] } } });
  assert.equal($(card, ".guests"), drawn);
  // A guest is called as on the scoreboard, also from another seat than the one of the beginning, and
  // from none, and goes by a number of the evening with an integration that doesn't tell it.
  card.hass = update(hass, evening([{ ...GUESTS[0], player: 3, seat: 4, legs: 9, matches: 9 }], { leaders: [] }));
  assert.deepEqual(guests(card), [["Player 4", "9", "9", "57"]]);
  card.hass = update(hass, evening([{ ...GUESTS[0], player: null, seat: 2, legs: 9, matches: 9 }], { leaders: [] }));
  assert.deepEqual(guests(card), [["Player 2", "9", "9", "57"]]);
  card.hass = update(hass, evening([{ ...GUESTS[0], player: null, legs: 9, matches: 9 }], { leaders: [] }));
  assert.deepEqual(guests(card), [["Guest 1", "9", "9", "57"]]);
});

test("six hours after the last visit it is the last evening, also where nothing else changes", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: Date.now() });
  const title = (card) => text(card, ".evening-section .section-label");
  // It began long ago, and somebody still plays.
  const { card } = setup({ ...profiles(ALEX), ...evening(GUESTS, { began: ago(15), last: ago(5) }) });
  assert.equal(title(card), "The evening so far");
  t.mock.timers.tick(HOUR - 1);
  assert.equal(title(card), "The evening so far");
  t.mock.timers.tick(1);
  assert.equal(title(card), "The last evening");
  // While the card is away, the time goes on, and it says so when it is back.
  const { card: away } = setup({ ...profiles(ALEX), ...evening(GUESTS, { last: ago(5) }) });
  const place = away.parentElement;
  place.replaceChildren();
  t.mock.timers.tick(2 * HOUR);
  assert.equal(title(away), "The evening so far");
  place.append(away);
  assert.equal(title(away), "The last evening");
  assert.equal(title(setup(evening(GUESTS, { last: null, legs: null, matches: "x", leaders: null })).card), "The last evening");
});

test("the evening shows once somebody has played against somebody", () => {
  const [guest, alex] = GUESTS;
  const shows = (states) => !$(setup({ ...profiles(ALEX), ...states }).card, ".evening-section").hidden;
  assert.deepEqual([{}, evening([]), evening("x")].map(shows), [false, false, false]);
  // Whoever trains alone has nothing to compare.
  assert.equal(shows(evening([alex], { matches: 0, legs: 3 })), false);
  assert.equal(shows(evening([alex, guest], { matches: 0, legs: 0 })), true);
  assert.equal(shows(evening([alex], { matches: 1 })), true);
  const less = setup(evening([alex, { key: "9", guest: 4, legs: "x" }], { leaders: null, legs: "x" })).card;
  assert.deepEqual(guests(less), [["Alex", "2", "4", "140"], ["Guest 4", "0", "0", "–"]]);
  assert.equal(text(less, ".evening-foot .muted"), "Played: Matches 3 · Legs 0");
  assert.equal($(setup(evening(GUESTS), { show_evening: false }).card, ".evening-section"), null);
});

test("a new evening asks once and forgets only the evening", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { card, hass } = setup({ ...profiles(ALEX), ...evening(GUESTS) });
  const says = () => text(card, "[data-new-evening]");
  const tap = () => $(card, "[data-new-evening]").click();
  assert.equal(says(), "New evening");
  tap();
  assert.equal(says(), "Confirm?");
  // Nobody taps a second time.
  t.mock.timers.tick(4000);
  assert.equal(says(), "New evening");
  $(card, ".evening-foot .muted").click();
  assert.equal(says(), "New evening");
  assert.deepEqual(hass.calls, []);
  tap();
  tap();
  assert.equal(says(), "New evening");
  assert.deepEqual(hass.calls, [["homedarts", "new_evening", {}]]);
});

test("head-to-head records and matches can be hidden and the title changed", () => {
  const states = {
    ...profiles(ALEX, LEA),
    ...lastMatch({ matches: MATCHES, head_to_head: [{ players: ["Alex", "Lea"], wins: [3, 1] }] }),
  };
  const { card } = setup(states, { show_head_to_head: false, show_matches: false, title: "League" });
  assert.equal($(card, ".h2h-section"), null);
  assert.equal($(card, ".matches-section"), null);
  assert.equal(text(card, ".title"), "League");
  assert.equal($$(card, ".profile").length, 2);
});

test("player names are shown as text, never as markup", () => {
  const evil = '<img src=x onerror="alert(1)">';
  const { card } = setup({
    ...profiles({ ...ALEX, name: evil }),
    ...lastMatch({
      head_to_head: [{ players: [evil, "Lea"], wins: [1, 0] }],
      matches: [{ ended: "2026-09-26T20:00:00+00:00", game: evil, winner: 1, players: [{ name: evil, legs: 1 }] }],
    }),
  });
  assert.equal($$(card, "img").length, 0);
  assert.equal(text(card, ".profile-name"), evil);
  assert.equal(text(card, ".versus .who"), evil);
  assert.equal(text(card, ".match .game"), evil);
  assert.equal(text(card, ".match b"), `${evil} 1`);
  assert.equal($(card, "[onerror]"), null);
});

test("the players card speaks German, also without a locale", () => {
  const hass = makeHass({ states: { ...profiles(ALEX), ...lastMatch({ matches: MATCHES.slice(0, 1) }) } });
  const card = mount("homedarts-players-card", { ...hass, locale: undefined, language: "de" });
  assert.equal(text(card, ".title"), "Spieler");
  assert.equal($(card, ".profile .muted").textContent, "Legs 12/20 · Matches 3/5");
  assert.deepEqual(rows($(card, ".profile")).slice(0, 3), [
    ["3-Dart-Average", "61,3"],
    ["First 9", "70,1"],
    ["Checkout", "31,3 %"],
  ]);
  assert.deepEqual(rows($(card, ".profile")).slice(3, 5), [
    ["MPR", "2,40"],
    ["Beste MPR", "3,10"],
  ]);
  assert.deepEqual(rows($(card, ".profile")).slice(-2), [
    ["Bestes 301-Leg", "12 Darts"],
    ["Bestes 501-Leg", "18 Darts"],
  ]);
  assert.equal(text(card, ".match .muted"), "26.09., 20:00");
});

// Export ---------------------------------------------------------------------

const NAME = "homedarts-all-20260927-201500-0123456789abcdef.zip";
const DOWNLOAD = `/api/homedarts/export/${NAME}`;

// Home Assistant's answers: the response of the action, then a signed path.
function connection(response) {
  const requests = [];
  const callWS = (message) => {
    // No voice has a name that somebody has spoken, see own-name.test.mjs.
    if (message.type === "homedarts/voice_packs") return Promise.resolve({ packs: [] });
    if (message.type === "homedarts/voice_names") return Promise.resolve({ away: [] });
    // Nobody has a birthday, see birthdays.test.mjs.
    if (message.type === "homedarts/birthday") return Promise.resolve({ birthday: "" });
    requests.push(message);
    if (message.type === "auth/sign_path") return Promise.resolve({ path: `${message.path}?authSig=signed` });
    return Promise.resolve({ context: {}, response });
  };
  return { requests, callWS };
}

// Clicks on download links, instead of navigating the test browser.
function downloads() {
  const clicked = [];
  const original = window.HTMLAnchorElement.prototype.click;
  window.HTMLAnchorElement.prototype.click = function click() {
    clicked.push({ href: this.getAttribute("href"), download: this.download, connected: this.isConnected });
  };
  return { clicked, restore: () => (window.HTMLAnchorElement.prototype.click = original) };
}

function notices(card) {
  const messages = [];
  card.addEventListener("hass-notification", (event) => messages.push(event.detail.message));
  return messages;
}

// The export is an action for administrators.
const ADMIN = { id: "8f1c", name: "Dennis", is_admin: true };

test("the export button is off by default, and only administrators get it", () => {
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) }, {}, { user: ADMIN });
  assert.equal($(card, ".export"), null);
  // A user without admin rights, or a page without a user, would only get an error.
  for (const user of [{ ...ADMIN, is_admin: false }, undefined]) {
    const other = setup({ ...profiles(ALEX), ...lastMatch({}) }, { export: true }, { user }).card;
    assert.equal($(other, ".export"), null);
    assert.equal(text(other, ".title"), "Players");
  }
  assert.ok($(setup({ ...profiles(ALEX), ...lastMatch({}) }, { export: true }, { user: ADMIN }).card, ".export"));
});

test("the export button writes every table and downloads the file with the user's login", async () => {
  const { requests, callWS } = connection({
    path: `/config/www/homedarts/${NAME}`,
    url: `/local/homedarts/${NAME}`,
    download: DOWNLOAD,
  });
  const { card } = setup(
    { ...profiles(ALEX), ...lastMatch({}) },
    { export: true },
    { callWS, user: ADMIN, device: { primary_config_entry: "entry-1", config_entries: ["other", "entry-1"] } }
  );
  const { clicked, restore } = downloads();
  try {
    const button = $(card, ".export");
    assert.equal(button.textContent, "Export");
    button.click();
    assert.equal(button.disabled, true);
    assert.equal(button.textContent, "Exporting …");
    // A second tap while the file is written does nothing.
    button.click();
    await settle();
    assert.deepEqual(requests, [
      {
        type: "call_service",
        domain: "homedarts",
        service: "export",
        service_data: { format: "csv", what: "all", config_entry_id: "entry-1" },
        return_response: true,
      },
      { type: "auth/sign_path", path: DOWNLOAD, expires: 60 },
    ]);
    assert.deepEqual(clicked, [{ href: `${DOWNLOAD}?authSig=signed`, download: NAME, connected: true }]);
    assert.equal($(card, "a"), null);
    assert.equal(button.disabled, false);
    assert.equal(button.textContent, "Export");
  } finally {
    restore();
  }
});

test("the export fits the number format of the user, unless the options choose one", async () => {
  const asked = async (language, config = {}) => {
    const { requests, callWS } = connection({ download: DOWNLOAD });
    const { restore } = downloads();
    try {
      const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) }, { export: true, ...config }, { language, callWS, user: ADMIN });
      $(card, ".export").click();
      await settle();
      return requests.find((request) => request.service_data).service_data.format;
    } finally {
      restore();
    }
  };
  // Excel opens a CSV in columns by the decimal mark: with a comma, those have semicolons.
  assert.deepEqual([await asked("de"), await asked("en")], ["csv_semicolon", "csv"]);
  assert.equal(await asked("de", { export_format: "csv" }), "csv");
});

test("the export can be JSON and picks the board's entry", async () => {
  const { requests, callWS } = connection({ download: DOWNLOAD.replace(".zip", ".json") });
  const { clicked, restore } = downloads();
  try {
    for (const [config, device] of [
      [{ export: true, export_format: "json" }, { config_entries: ["entry-2"] }],
      [{ export: true, export_format: "xml" }, {}],
    ]) {
      const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) }, config, { callWS, device, user: ADMIN });
      $(card, ".export").click();
      await settle();
    }
    assert.deepEqual(
      requests.filter((request) => request.service_data).map((request) => request.service_data),
      [
        { format: "json", what: "all", config_entry_id: "entry-2" },
        { format: "csv", what: "all" },
      ]
    );
    assert.deepEqual(
      clicked.map((link) => link.download),
      [NAME.replace(".zip", ".json"), NAME.replace(".zip", ".json")]
    );
  } finally {
    restore();
  }
});

test("a failed export shows why and leaves the button ready", async () => {
  const answers = [
    () => Promise.reject(new Error("The export could not be written: disk full")),
    () => Promise.resolve({ response: { url: null, path: "/config/exports/x.csv" } }),
    () => Promise.reject({}),
    // Only exports of the integration are downloaded.
    () => Promise.resolve({ response: { download: "https://example.com/x.zip" } }),
  ];
  const callWS = () => answers.shift()();
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) }, { export: true }, { callWS, user: ADMIN });
  const messages = notices(card);
  const { clicked, restore } = downloads();
  try {
    for (let attempt = 0; attempt < 4; attempt += 1) {
      $(card, ".export").click();
      await settle();
    }
    assert.deepEqual(messages, [
      "Export failed: The export could not be written: disk full",
      "Export failed: /config/exports/x.csv",
      "Export failed",
      "Export failed",
    ]);
    assert.deepEqual(clicked, []);
    assert.equal($(card, ".export").disabled, false);
  } finally {
    restore();
  }
});


test("the export needs Home Assistant's connection and no preview", async () => {
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({}) }, { export: true }, { user: ADMIN });
  const messages = notices(card);
  card.preview = true;
  $(card, ".export").click();
  await settle();
  assert.deepEqual(messages, []);
  card.preview = false;
  $(card, ".export").click();
  await settle();
  assert.equal(messages.length, 1);
  assert.match(messages[0], /^Export failed: /);
});

test("the export button speaks German", () => {
  const hass = makeHass({ language: "de", states: { ...profiles(ALEX), ...lastMatch({}) }, user: ADMIN });
  const card = mount("homedarts-players-card", hass, { export: true });
  assert.equal(text(card, ".export"), "Exportieren");
});

// Renaming, merging and deleting a profile: a menu on each profile, for administrators, and a
// dialog that asks before each action.
const SAM = { name: "Sam", legs_played: 1, legs_won: 1, matches_played: 1, matches_won: 1 };
const press = (target, key) =>
  target.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true, cancelable: true }));
const tap = (target) => target.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true, composed: true }));
const menuButton = (card, name) => $$(card, "[data-manage]").find((button) => button.dataset.manage === name);
const items = (card) => $$(card, ".manage-menu [role=menuitem]");
const focused = (card) => card.shadowRoot.activeElement;
const submit = (card) => $(card, ".manage-form").dispatchEvent(new window.Event("submit", { cancelable: true }));
const typed = (input, value) => {
  input.value = value;
  input.dispatchEvent(new window.Event("input", { bubbles: true }));
};

function manage(card, name, action) {
  menuButton(card, name).click();
  items(card)
    .find((item) => item.dataset.action === action)
    .click();
  return $(card, ".manage-dialog");
}

test("a card built anew, as with every key in its editor, listens for a tap elsewhere only once", () => {
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  const listeners = new Set();
  const add = card.shadowRoot.addEventListener;
  card.shadowRoot.addEventListener = function (type, listener, ...rest) {
    if (type === "pointerdown") listeners.add(listener);
    return add.call(this, type, listener, ...rest);
  };
  for (const title of ["P", "Pl", "Pla"]) card.setConfig({ type: "custom:homedarts-players-card", title });
  assert.equal(listeners.size, 1);
  menuButton(card, "Alex").click();
  tap($(card, ".title"));
  assert.equal($(card, ".manage-menu"), null);
});

test("only administrators get the menu of a profile", () => {
  for (const user of [{ ...ADMIN, is_admin: false }, undefined]) {
    const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user });
    assert.deepEqual($$(card, "[data-manage]"), []);
    assert.equal($(card, ".manage-dialog"), null);
  }
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  const button = menuButton(card, "Alex");
  assert.equal(button.getAttribute("aria-label"), "Manage Alex");
  assert.equal(button.getAttribute("aria-haspopup"), "menu");
  assert.equal(button.getAttribute("aria-expanded"), "false");
  assert.equal($(card, ".profile-name span").textContent, "Alex");
  assert.equal($(card, ".manage-menu"), null);
});

test("the menu of a profile opens with a click or the arrows and goes with Escape, Tab or a tap elsewhere", () => {
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  menuButton(card, "Alex").click();
  assert.equal(menuButton(card, "Alex").getAttribute("aria-expanded"), "true");
  const menu = $(card, ".manage-menu");
  assert.equal(menu.getAttribute("role"), "menu");
  assert.equal(menu.getAttribute("aria-label"), "Manage Alex");
  assert.deepEqual(
    items(card).map((item) => [item.textContent, item.tabIndex]),
    [
      ["Nickname and birthday", -1],
      ["Rename", -1],
      ["Merge into …", -1],
      ["Delete", -1],
    ]
  );
  assert.equal(focused(card), items(card)[0]);
  // The arrows go round, Home and End to either end; other keys do nothing.
  for (const [key, index] of [
    ["ArrowDown", 1],
    ["End", 3],
    ["ArrowDown", 0],
    ["ArrowUp", 3],
    ["Home", 0],
    ["a", 0],
  ]) {
    press(focused(card), key);
    assert.equal(focused(card), items(card)[index], key);
  }
  press(focused(card), "Escape");
  assert.equal($(card, ".manage-menu"), null);
  assert.equal(focused(card), menuButton(card, "Alex"));
  // The up arrow opens it at its last action; the arrows of an open menu's button keep it.
  press(menuButton(card, "Alex"), "ArrowUp");
  assert.equal(focused(card), items(card)[3]);
  press(menuButton(card, "Alex"), "ArrowDown");
  assert.equal(items(card).length, 4);
  press(menuButton(card, "Alex"), "x");
  press(items(card)[0], "Tab");
  assert.equal($(card, ".manage-menu"), null);
  assert.equal(focused(card), menuButton(card, "Alex"));
  press(menuButton(card, "Lea"), "ArrowDown");
  assert.equal(menuButton(card, "Lea").getAttribute("aria-expanded"), "true");
  // A key or a click elsewhere in the profiles is no action.
  press($(card, ".compare tbody td"), "ArrowDown");
  $(card, ".compare tbody td").click();
  assert.equal(items(card).length, 4);
  // Another profile's button opens its menu; the same button closes it.
  menuButton(card, "Alex").click();
  assert.equal(menuButton(card, "Lea").getAttribute("aria-expanded"), "false");
  menuButton(card, "Alex").click();
  assert.equal($(card, ".manage-menu"), null);
  // A tap inside the menu keeps it, a tap elsewhere closes it.
  menuButton(card, "Alex").click();
  tap(items(card)[1]);
  tap(menuButton(card, "Alex"));
  assert.equal(items(card).length, 4);
  tap($(card, ".title"));
  assert.equal($(card, ".manage-menu"), null);
  tap($(card, ".title"));
});

test("one profile has nothing to merge into, and a preview opens no menu", () => {
  const { card, hass } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  menuButton(card, "Lea").click();
  // A profile that goes away takes its open menu along.
  card.hass = update(hass, profiles(ALEX));
  assert.equal($(card, ".manage-menu"), null);
  menuButton(card, "Alex").click();
  assert.deepEqual(
    items(card).map((item) => item.dataset.action),
    ["nick", "rename", "delete"]
  );
  menuButton(card, "Alex").click();
  card.preview = true;
  menuButton(card, "Alex").click();
  assert.equal($(card, ".manage-menu"), null);
});

test("renaming asks for the new name, says when it joins another profile and calls the action", async () => {
  const { requests, callWS } = connection(null);
  const { card, hass } = setup(
    { ...profiles(ALEX, LEA), ...lastMatch({}) },
    {},
    { callWS, user: ADMIN, device: { config_entry_id: "entry-1" } }
  );
  const dialog = manage(card, "Alex", "rename");
  assert.equal(dialog.open, true);
  assert.equal($(card, ".manage-menu"), null);
  assert.equal(dialog.getAttribute("aria-labelledby"), "manage-title");
  assert.equal(dialog.querySelector("#manage-title").textContent, "Rename Alex");
  const input = dialog.querySelector("input");
  assert.equal(focused(card), input);
  assert.equal(input.value, "Alex");
  assert.equal(input.closest("label").textContent, "New name");
  const hint = dialog.querySelector(".manage-hint");
  const kept = "Statistics, badges, records and the link to a person keep the new name.";
  assert.equal(hint.textContent, kept);
  typed(input, " LEA ");
  assert.equal(hint.textContent, "Lea has a profile already: both become one profile, as if one player had thrown every dart.");
  for (const value of ["ALEX", "Al"]) {
    typed(input, value);
    assert.equal(hint.textContent, kept);
  }
  const confirm = dialog.querySelector(".manage-confirm");
  assert.equal(confirm.textContent, "Rename");
  assert.equal(confirm.classList.contains("confirm"), false);
  // Without a name, nothing happens.
  input.value = "  ";
  submit(card);
  assert.deepEqual(requests, []);
  input.value = " Al ";
  submit(card);
  assert.equal(confirm.disabled, true);
  submit(card);
  await settle();
  assert.deepEqual(requests, [
    {
      type: "call_service",
      domain: "homedarts",
      service: "rename_player",
      service_data: { player: "Alex", new_name: "Al", config_entry_id: "entry-1" },
    },
  ]);
  assert.equal(dialog.open, false);
  // The keyboard comes back to the menu button once the profiles show the new name.
  const later = update(hass, lastMatch({ matches: [] }));
  card.hass = later;
  card.hass = update(later, profiles({ ...ALEX, name: "Al" }, LEA));
  assert.equal(focused(card), menuButton(card, "Al"));
});

test("merging offers the other players and calls the action with the one that keeps the profile", async () => {
  const { requests, callWS } = connection(null);
  const { card } = setup({ ...profiles(ALEX, LEA, SAM), ...lastMatch({}) }, {}, { callWS, user: ADMIN });
  const dialog = manage(card, "Alex", "merge");
  assert.equal(dialog.querySelector("h2").textContent, "Merge Alex into …");
  const select = dialog.querySelector("select");
  assert.equal(focused(card), select);
  assert.equal(select.closest("label").textContent.startsWith("Player who keeps the profile"), true);
  assert.deepEqual(
    [...select.options].map((option) => option.textContent),
    ["Lea", "Sam"]
  );
  assert.match(dialog.querySelector(".manage-body p").textContent, /^The statistics, badges and records of Alex go/);
  const confirm = dialog.querySelector(".manage-confirm");
  assert.equal(confirm.textContent, "Merge");
  assert.equal(confirm.classList.contains("confirm"), true);
  await settle();
  select.value = "Sam";
  select.dispatchEvent(new window.Event("input", { bubbles: true }));
  submit(card);
  await settle();
  assert.deepEqual(
    requests.map((request) => [request.service, request.service_data]),
    [["rename_player", { player: "Alex", new_name: "Sam" }]]
  );
  assert.equal(dialog.open, false);
});

test("deleting asks first, starts on Cancel and calls the action", async () => {
  const { requests, callWS } = connection(null);
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { callWS, user: ADMIN });
  const dialog = manage(card, "Lea", "delete");
  assert.equal(dialog.querySelector("h2").textContent, "Delete Lea?");
  assert.match(dialog.querySelector(".manage-body").textContent, /This cannot be undone\.$/);
  assert.equal(focused(card), dialog.querySelector(".manage-cancel"));
  assert.equal(dialog.querySelector(".manage-confirm").textContent, "Delete");
  await settle();
  submit(card);
  await settle();
  assert.deepEqual(
    requests.map((request) => [request.service, request.service_data]),
    [["delete_player", { name: "Lea" }]]
  );
  assert.equal(dialog.open, false);
});

test("Cancel closes the dialog and the keyboard goes back to the menu button", () => {
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  const dialog = manage(card, "Alex", "rename");
  dialog.querySelector(".manage-cancel").click();
  assert.equal(dialog.open, false);
  assert.equal(focused(card), menuButton(card, "Alex"));
  // A dialog closed from elsewhere brings the keyboard back, too.
  manage(card, "Alex", "rename");
  menuButton(card, "Lea").focus();
  dialog.close();
  assert.equal(focused(card), menuButton(card, "Alex"));
});

test("a refused action keeps the dialog open with the reason", async () => {
  const answers = [
    () => Promise.reject({ code: "service_validation_error", message: "Lea and Alex both play the match being played." }),
    () => Promise.reject({}),
    () => Promise.reject(),
  ];
  const callWS = ({ type }) => (type === "call_service" ? answers.shift()() : Promise.resolve({ packs: [] }));
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { callWS, user: ADMIN });
  const dialog = manage(card, "Lea", "merge");
  const error = dialog.querySelector(".manage-error");
  assert.equal(error.getAttribute("role"), "alert");
  assert.equal(error.hidden, true);
  await settle();
  const reasons = [];
  for (let attempt = 0; attempt < 3; attempt += 1) {
    submit(card);
    await settle();
    reasons.push(error.hidden ? null : error.textContent);
  }
  assert.deepEqual(reasons, [
    "Lea and Alex both play the match being played.",
    "That did not work. Try again.",
    "That did not work. Try again.",
  ]);
  assert.equal(dialog.open, true);
  assert.equal(dialog.querySelector(".manage-confirm").disabled, false);
  // The next dialog starts without the reason of the last one.
  dialog.close();
  manage(card, "Lea", "delete");
  assert.equal(error.hidden, true);
});

test("an answer counts for the dialog that asked for it, not for the next one", async () => {
  const asked = [];
  const callWS = ({ type }) =>
    type === "call_service" ? new Promise((resolve, reject) => asked.push({ resolve, reject })) : Promise.resolve({ packs: [] });
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({}) }, {}, { callWS, user: ADMIN });
  const dialog = manage(card, "Alex", "delete");
  const error = dialog.querySelector(".manage-error");
  await settle();
  submit(card);
  // Closed before the answer came, and another one open: it can be confirmed at once.
  dialog.close();
  manage(card, "Lea", "rename");
  assert.equal(dialog.querySelector(".manage-confirm").disabled, false);
  asked[0].resolve();
  await settle();
  assert.equal(dialog.open, true);
  submit(card);
  dialog.close();
  manage(card, "Alex", "merge");
  asked[1].reject(new Error("Lea plays the match being played."));
  await settle();
  assert.equal(error.hidden, true);
  // Its own answer closes it.
  submit(card);
  asked[2].resolve();
  await settle();
  assert.equal(dialog.open, false);
});

test("the menu and its dialog speak German", () => {
  const hass = makeHass({ language: "de", states: { ...profiles(ALEX, LEA), ...lastMatch({}) }, user: ADMIN });
  const card = mount("homedarts-players-card", hass, {});
  assert.equal(menuButton(card, "Alex").getAttribute("aria-label"), "Alex verwalten");
  const dialog = manage(card, "Alex", "merge");
  assert.equal(dialog.querySelector("h2").textContent, "Alex zusammenführen mit …");
  assert.equal(dialog.querySelector(".manage-cancel").textContent, "Abbrechen");
  assert.equal(dialog.querySelector(".manage-confirm").textContent, "Zusammenführen");
});

// axe-core, the engine of the accessibility check in a real browser, runs its rules that need
// no layout here too: the roles of the menu and its items, the names of buttons and fields.
test("the open menu and its dialog pass axe-core's WCAG 2.1 A and AA rules", async () => {
  window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const audit = async (element) => {
    const result = await window.axe.run(element, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] });
    // Arrays of the page's window, made arrays of the tests.
    return { violations: Array.from(result.violations, (rule) => rule.id), passes: Array.from(result.passes, (rule) => rule.id) };
  };
  const rated = { ...ALEX, rating: 1036.6, rated_matches: 5 };
  const { card } = setup({ ...profiles(rated, LEA), ...lastMatch({}) }, {}, { user: ADMIN });
  menuButton(card, "Alex").click();
  const menu = await audit($(card, "ha-card"));
  assert.deepEqual(menu.violations, []);
  for (const rule of ["aria-required-children", "aria-required-parent", "aria-allowed-attr", "button-name"]) {
    assert.ok(menu.passes.includes(rule), rule);
  }
  menuButton(card, "Alex").click();
  for (const action of ["rename", "merge", "delete"]) {
    const dialog = manage(card, "Alex", action);
    const checked = await audit(dialog);
    assert.deepEqual(checked.violations, [], action);
    assert.ok(checked.passes.includes("button-name"), action);
    // The new name is a field with a label, the player to merge into a list with one.
    const field = { rename: "label", merge: "select-name" }[action];
    if (field) assert.ok(checked.passes.includes(field), action);
    dialog.close();
  }
});

// A match of the history that keeps its summary, and the numbers the integration answers for it.
const KEPT = {
  ended: "2026-11-11T20:00:00+00:00",
  game: 501,
  legs_to_win: 2,
  sets_to_win: 1,
  winner: 2,
  details: true,
  players: [
    { name: "Alex", legs: 1, sets: 0, match_legs: 1, average: 58.3 },
    { name: "Lea", legs: 2, sets: 1, match_legs: 2, average: 61.2 },
  ],
};
const NUMBERS = {
  ended: KEPT.ended,
  double_out: true,
  players: [
    {
      player: 1,
      name: "Alex",
      legs: 1,
      sets: 0,
      darts: 51,
      average: 58.3,
      first_9_average: 70.1,
      checkouts: 1,
      darts_at_double: 4,
      checkout_rate: 25,
      scores_180: 1,
      best_leg: 21,
    },
    {
      player: 2,
      name: "Lea",
      legs: 2,
      sets: 1,
      darts: 48,
      average: 61.2,
      first_9_average: 65,
      checkouts: 2,
      darts_at_double: 3,
      checkout_rate: 66.7,
      scores_180: 0,
      best_leg: 18,
    },
  ],
};
// The integration's answers, one after the other, the last one for every further
// question: numbers, or an error that it throws.
function summaries(...answers) {
  const requests = [];
  const callWS = (message) => {
    requests.push(message);
    const answer = answers.length > 1 ? answers.shift() : answers[0];
    return answer instanceof Error ? Promise.reject(answer) : Promise.resolve(structuredClone(answer));
  };
  return { requests, callWS };
}
const summaryText = (card) => text(card, ".match-summary");
const opener = (card) => $(card, "button.match");
const asked = (requests) => requests.map((request) => [request.type, request.device_id, request.ended]);

test("a tap on a match of the history opens its summary, as the integration answers for it", async () => {
  const { requests, callWS } = summaries(NUMBERS);
  const states = { ...profiles(ALEX, LEA), ...lastMatch({ matches: [KEPT, MATCHES[1]] }) };
  let { hass, card } = setup(states, {}, { callWS });
  // A match whose summary the history does not keep stays a plain row.
  assert.deepEqual(
    $$(card, ".match").map((row) => row.tagName),
    ["BUTTON", "DIV"]
  );
  assert.equal(opener(card).getAttribute("aria-expanded"), "false");
  assert.equal($(card, ".match-summary"), null);
  opener(card).click();
  assert.equal(opener(card).getAttribute("aria-expanded"), "true");
  assert.equal(summaryText(card), "Loading the summary …");
  // Another render while it loads asks no second time.
  card.hass = hass = update(hass, profiles(ALEX));
  await settle();
  assert.deepEqual(asked(requests), [["homedarts/match_summary", DEVICE, KEPT.ended]]);
  const table = $(card, ".match-summary table.summary");
  assert.deepEqual(
    [...table.querySelectorAll("thead th")].map((cell) => cell.textContent),
    ["Match summary", "Alex", "Lea Winner"]
  );
  assert.deepEqual(
    [...table.querySelectorAll("tbody tr")].slice(0, 2).map((row) => [...row.children].map((cell) => cell.textContent)),
    [
      ["Legs", "1", "2"],
      ["3-dart avg.", "58.3", "61.2"],
    ]
  );
  // Closed and opened again, the card shows what it has without asking again.
  opener(card).click();
  assert.equal($(card, ".match-summary"), null);
  opener(card).click();
  assert.ok($(card, ".match-summary table"));
  assert.equal(requests.length, 1);
  // A renamed profile renames the history, and the card asks for the summary anew.
  const renamed = { ...KEPT, players: [{ ...KEPT.players[0], name: "Alexa" }, KEPT.players[1]] };
  card.hass = hass = update(hass, lastMatch({ matches: [renamed] }));
  await settle();
  assert.equal(requests.length, 2);
  assert.ok($(card, ".match-summary table"));
  // A match that left the history closes, and stays closed when it shows again.
  card.hass = hass = update(hass, lastMatch({ matches: [] }));
  card.hass = update(hass, lastMatch({ matches: [renamed] }));
  assert.equal(opener(card).getAttribute("aria-expanded"), "false");
  assert.equal($(card, ".match-summary"), null);
  // A tap beside the rows does nothing.
  $(card, ".matches").click();
  assert.equal(opener(card).getAttribute("aria-expanded"), "false");
});

test("a summary that comes during the next tap leaves the tap its button", async () => {
  const { callWS } = summaries(NUMBERS);
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({ matches: [KEPT] }) }, {}, { callWS });
  opener(card).click();
  const button = opener(card);
  button.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true }));
  await settle();
  assert.deepEqual([opener(card) === button, summaryText(card)], [true, "Loading the summary …"]);
  button.click();
  assert.equal($(card, ".match-summary"), null);
  // What waited is drawn right after the tap.
  await new Promise((resolve) => setTimeout(resolve, 5));
  opener(card).click();
  assert.ok($(card, ".match-summary table"));
});

test("a summary that did not load says so, and a tap on its match asks again", async () => {
  const { requests, callWS } = summaries(new Error("not_found"), NUMBERS);
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({ matches: [KEPT] }) }, {}, { callWS });
  opener(card).click();
  await settle();
  assert.equal(summaryText(card), "The summary did not load. Tap the match to try again.");
  assert.equal($(card, ".match-summary p").getAttribute("role"), "alert");
  opener(card).click();
  assert.equal(opener(card).getAttribute("aria-expanded"), "true");
  assert.equal(summaryText(card), "Loading the summary …");
  await settle();
  assert.ok($(card, ".match-summary table"));
  assert.equal(requests.length, 2);
  // Without Home Assistant's connection, nothing loads; another match opens beside it.
  const matches = [KEPT, { ...KEPT, ended: "2026-11-10T20:00:00+00:00" }];
  const offline = setup({ ...profiles(ALEX), ...lastMatch({ matches }) }).card;
  $$(offline, "button.match")[0].click();
  assert.equal(summaryText(offline), "The summary did not load. Tap the match to try again.");
  $$(offline, "button.match")[1].click();
  assert.deepEqual(
    $$(offline, "button.match").map((button) => button.getAttribute("aria-expanded")),
    ["true", "true"]
  );
});

test("an answer without the numbers of two players is retried like a failed one", async () => {
  const { requests, callWS } = summaries({ double_out: true, players: [] }, NUMBERS);
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({ matches: [KEPT] }) }, {}, { callWS });
  opener(card).click();
  await settle();
  assert.equal(summaryText(card), "The summary did not load. Tap the match to try again.");
  // The tap asks again instead of closing the match.
  opener(card).click();
  assert.equal(opener(card).getAttribute("aria-expanded"), "true");
  await settle();
  assert.ok($(card, ".match-summary table"));
  assert.equal(requests.length, 2);
});

test("the card lists the latest ten matches, and all of them with the link below", () => {
  const matches = Array.from({ length: 12 }, (_, index) => ({
    ...KEPT,
    ended: `2026-11-${String(index + 1).padStart(2, "0")}T20:00:00+00:00`,
  }));
  const { card } = setup({ ...profiles(ALEX), ...lastMatch({ matches }) }, {}, { language: "de" });
  assert.equal($$(card, ".match").length, 10);
  const link = () => $(card, ".more-matches");
  assert.equal(link().textContent, "Alle 12 Matches");
  assert.equal(link().getAttribute("aria-expanded"), "false");
  link().click();
  assert.equal($$(card, ".match").length, 12);
  assert.equal(link().textContent, "Weniger anzeigen");
  link().click();
  assert.equal($$(card, ".match").length, 10);
});

test("the open summary of a match passes axe-core's WCAG 2.1 A and AA rules", async () => {
  if (!window.axe) window.eval(readFileSync(new URL("../../node_modules/axe-core/axe.min.js", import.meta.url), "utf8"));
  const { callWS } = summaries(NUMBERS);
  const { card } = setup({ ...profiles(ALEX, LEA), ...lastMatch({ matches: [KEPT] }) }, {}, { callWS });
  opener(card).click();
  await settle();
  const result = await window.axe.run($(card, ".matches-section"), {
    runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
  });
  assert.deepEqual(
    Array.from(result.violations, (rule) => rule.id),
    []
  );
  assert.ok(Array.from(result.passes, (rule) => rule.id).includes("button-name"));
});
