// The large details as a browser lays them out, which alone knows where a line breaks and what is cut: recorded games
// with long names, on the screens where it was tight. Without an installed browser, details.test.mjs has the rest.
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";

import { browserAt, openBrowser, serve } from "../../docs/playground/check-skin.mjs";
import { noBrowser, siteIn } from "./check-site.mjs";
import { STATES } from "./skins.mjs";

const scratch = mkdtempSync(join(tmpdir(), "details-layout-"));
const LONG = ["Alexandra", "Sebastian", "Christopher", "Johannes", "Katharina", "Franziska"];
const TV = [1920, 1080];
const HD = [1280, 720];
const PHONE = [844, 390];
let site;
let browser;

/* These run in the page. */
/* global homedartsTest */
const inPage = {
  begin: async () => {
    const { defineHomeElements } = await import("/demo/demo.js");
    const cards = await import("/demo/homedarts-card.js");
    const games = await import("/playground/games.js");
    defineHomeElements(window);
    cards.register();
    window.homedartsTest = games;
    document.documentElement.classList.add("full");
  },
  draw: async ({ practice, drill, details, full, language, without }) => {
    const { Board, hassOf } = homedartsTest;
    const board = new Board("board", "Dartboard");
    const move = { game: { state: practice.state, ...practice.attributes }, training: { state: "unknown", ...(drill ? { ...drill.attributes, state: drill.state } : {}) }, beds: [] };
    const card = document.createElement("homedarts-scoreboard-card");
    card.setConfig({ type: "custom:homedarts-scoreboard-card", device_id: "board", lobby: false, voice: false, moments: "off", tricks: "off", full_height: full, details });
    card.hass = hassOf([board], [board.states(move)], { language });
    card.layout = "panel";
    card.toggleAttribute("alone", full);
    document.body.replaceChildren(card);
    await document.fonts.ready;
    // What a browser does that doesn't know a word of a selector: it drops the whole rule.
    const drop = (rules) => {
      for (let index = rules.cssRules.length - 1; index >= 0; index -= 1) {
        const rule = rules.cssRules[index];
        if (rule.selectorText?.includes(without)) rules.deleteRule(index);
        else if (rule.cssRules) drop(rule);
      }
    };
    if (without) for (const sheet of card.shadowRoot.styleSheets) drop(sheet);
    await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve)));
    const all = (selector) => [...card.shadowRoot.querySelectorAll(selector)].filter((one) => one.getBoundingClientRect().height > 0);
    const box = (one) => one.getBoundingClientRect();
    const size = (selector) => Math.round(10 * parseFloat(getComputedStyle(all(selector)[0]).fontSize)) / 10;
    const words = (one) => {
      const range = document.createRange();
      range.selectNodeContents(one);
      return range.getBoundingClientRect();
    };
    const main = all(".main")[0];
    const route = all(".players > .player .route-line").find((line) => line.children.length);
    // What isn't cut off below: a letter ends well above the end of its line.
    const letters = (one) => words(one).bottom - 0.25 * size(".details-line");
    const kept = (line) => [...line.children].filter((part) => letters(part) <= box(line).bottom + 1).length;
    return {
      // How far what stands in the room of the game reaches beyond it.
      beyond: Math.round(main.scrollHeight - main.clientHeight),
      below: all(".cricket").map((table) => Math.round(box(table).bottom - box(main).bottom))[0],
      sizes: Object.fromEntries(Object.entries({ mark: ".cricket tbody td", rate: ".cricket tr.detail td", score: ".players .big", detail: ".players .details-line", target: ".single > .big", holes: ".scorecard td", partner: ".members > *" }).filter(([, selector]) => all(selector).length).map(([name, selector]) => [name, size(selector)])),
      // Words of the route that end before their end, or outside of their tile.
      cut: route ? [route, ...route.querySelectorAll("*")].filter((one) => one.scrollWidth > one.clientWidth + 1 || box(one).right > box(route.closest(".player")).right + 1).map((one) => one.textContent) : [],
      // How far the route reaches into the line below it.
      over: route ? Math.round(Math.max(...[...route.children].map((part) => words(part).bottom)) - Math.min(...all(".player.active .members > *, .player.active .details-line > *").map((part) => words(part).top))) : 0,
      // Where everything in the tiles stands, and what of the hunt in Gotcha reaches beyond its line or its tile.
      places: all(".players .sheet > *").map((one) => [box(one).top, box(one).height].map(Math.round).join()),
      hunts: all(".chase").filter((one) => [one, one.closest(".route-line")].some(({ scrollWidth, clientWidth }) => scrollWidth > clientWidth + 1) || box(one).height > 1.7 * parseFloat(getComputedStyle(one.closest(".route-line")).fontSize)).map((one) => one.textContent),
      kept: all(".details-line").map(kept),
      details: all(".details-line").map((line) => line.textContent),
    };
  },
};

const asked = { details: "large", full: true, language: "en", without: "" };
async function seen(game, [width, height], more = {}) {
  await browser.size({ width, height });
  return browser.run(inPage.draw, { ...asked, ...game, ...more });
}
// A recorded state with other names and what else is different.
function stateOf(kind, moment, { names = [], ...more } = {}) {
  const { practice, drill } = structuredClone(STATES.find((one) => one.game === kind && one.moment === moment));
  for (const score of practice.attributes.scores ?? []) if (!score.bot) score.name = names[score.player - 1] ?? score.name;
  Object.assign(practice.attributes, more);
  return { practice, drill };
}

before(async () => {
  if (noBrowser) return;
  site = await serve(siteIn(scratch), { folder: scratch, names: [] });
  browser = await openBrowser(browserAt());
  await browser.send("Page.navigate", { url: `${site.address}playground/stage.html` });
  // The page that was there before answers until the new one has loaded.
  for (let tries = 0; !(await browser.run(() => document.readyState === "complete" && location.pathname.endsWith("stage.html"))); tries += 1) {
    assert.ok(tries < 600, "the page didn't load");
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  await browser.run(inPage.begin);
}, { timeout: 120000 });
after(async () => {
  await browser?.close();
  site?.close();
  rmSync(scratch, { recursive: true, force: true });
});
const drawn = (name, action) => test(name, { skip: noBrowser, timeout: 60000 }, action);

drawn("the names of two teams of three leave the last row of Cricket its room", async () => {
  const { practice } = stateOf("cricket", "two teams");
  const [score] = practice.attributes.scores;
  const teams = [{ team: 1, name: "A", players: [1, 3, 5] }, { team: 2, name: "B", players: [2, 4, 6] }];
  const match = (names) => ({ practice: { ...practice, attributes: { ...practice.attributes, teams, legs_to_win: 3, sets_to_win: 2, scores: names.map((name, index) => ({ ...score, player: index + 1, name })) } } });
  for (const [size, details] of [[TV, "large"], [TV, "very_large"], [HD, "very_large"], [[1180, 820], "large"], [PHONE, "large"]]) {
    const long = await seen(match(LONG), size, { details });
    assert.ok(long.below <= 1, `${size} ${details}: ${long.below} px below the room`);
    // Short names take one line, and what they leave goes to the marks.
    const short = await seen(match(["Al", "Sam", "Kim", "Lea", "Bo", "Mia"]), size, { details });
    assert.ok(short.below <= 1 && short.sizes.mark > long.sizes.mark, `${size} ${details}: ${short.sizes.mark} > ${long.sizes.mark}`);
  }
});

drawn("whom the bot goes for is told to its last letter", async () => {
  for (const [kind, moment] of [["killer", "the bot goes for somebody"], ["gotcha", "the bot goes for somebody"]]) {
    for (const size of [TV, HD, [1024, 768], PHONE, [390, 844]]) {
      for (const [details, language] of [["large", "en"], ["very_large", "de"]]) {
        const { cut } = await seen(stateOf(kind, moment, { names: ["Christopher", "Alexandra-Marie"] }), size, { details, language });
        assert.deepEqual(cut, [], `${kind} ${size} ${details} ${language}`);
      }
    }
  }
});

drawn("a browser that doesn't know :has() keeps the route off the line below it", async () => {
  for (const [kind, moment] of [["301", "a finish out of reach, so darts to set one up"], ["301", "two teams"]]) {
    const game = stateOf(kind, moment);
    game.practice.attributes.setup = { route: "T20 T20 T20", leave: 121 };
    game.practice.attributes.checkout = null;
    for (const size of [HD, [768, 1024], [390, 844]]) {
      for (const without of ["", ":has("]) {
        const { over, cut } = await seen(game, size, { without });
        assert.ok(over <= 1 && !cut.length, `${moment} ${size} ${without}: ${over} px over the line below, ${cut}`);
      }
    }
  }
});

drawn("a game of Gotcha to 1001 tells the points to go with their number", async () => {
  const game = stateOf("gotcha", "straight out");
  const [score] = game.practice.attributes.scores;
  const players = (count) => Array.from({ length: count }, (_, index) => ({ ...score, player: index + 1, name: LONG[index], points: 1, left: 1000 }));
  for (const count of [2, 3, 4]) for (const size of [TV, HD, [1180, 820], [1024, 768], [768, 1024]]) {
    for (const language of ["en", "de", "nl", "fr", "es", "pl"]) {
      game.practice.attributes.scores = players(count);
      const { kept, details } = await seen(game, size, { details: "very_large", language });
      assert.deepEqual(kept.filter((parts) => !parts).length, details.filter((line) => !line).length, `${size} ${language}: ${details}`);
      assert.match(details.join(), /1000/);
    }
  }
});

drawn("whom somebody can catch in Gotcha moves nothing on the tiles, whatever it says", async () => {
  const game = stateOf("gotcha", "others ahead, within reach and out of it");
  const [score] = game.practice.attributes.scores;
  const points = [63, 89, 180, 20, 226, 100, 47];
  const at = (count, mine, visit) => {
    const scores = [mine, ...points].slice(0, count).map((own, index) => ({ ...score, player: index + 1, name: `P${index + 1}`, points: own, left: 301 - own }));
    return { practice: { ...game.practice, attributes: { ...game.practice.attributes, scores, visit } } };
  };
  for (const count of [2, 3, 4, 8]) for (const size of [TV, [1080, 1920], [1024, 768], [390, 844], PHONE]) {
    for (const language of ["en", "de", "nl", "fr", "es", "pl"]) {
      const told = `${count} players, ${size}, ${language}`;
      // Whoever leads has nobody to catch.
      const { places } = await seen(at(count, 290, []), size, { details: "normal", language });
      for (const [mine, visit] of [[26, []], [46, ["S20"]], [46, ["S20", "MISS", "MISS"]]]) {
        const now = await seen(at(count, mine, visit), size, { details: "normal", language });
        assert.deepEqual(now.places, places, told);
        assert.deepEqual(now.hunts, [], told);
      }
    }
  }
});

drawn("nothing gets smaller with the large details than without them", async () => {
  const golf = stateOf("golf", "the last but one of 18 holes");
  const alone = stateOf("cricket", "alone", { game: "tactics", numbers: [20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 25] });
  alone.practice.attributes.scores[0].marks = [3, 1, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0];
  const two = structuredClone(alone);
  two.practice.attributes.scores = ["Lea", "Sam"].map((name, index) => ({ ...alone.practice.attributes.scores[0], player: index + 1, name, points: 40 * index }));
  for (const [game, part, sizes] of [[golf, "holes", [HD, PHONE]], [alone, "rate", [HD, PHONE]], [two, "rate", [HD, PHONE]]]) {
    for (const size of sizes) {
      const all = [];
      for (const details of ["normal", "large", "very_large"]) all.push((await seen(game, size, { details })).sizes[part]);
      const [normal, large, very] = all;
      assert.ok(large >= normal && very >= normal, `${part} ${size}: ${normal}, ${large}, ${very}`);
    }
  }
});

drawn("Tactics on a low phone gives the marks and the marks per round the room of the lines that it leaves out", async () => {
  const game = stateOf("cricket", "alone", { game: "tactics", numbers: [20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 25] });
  const [score] = game.practice.attributes.scores;
  game.practice.attributes.scores = ["Lea", "Sam"].map((name, index) => ({ ...score, player: index + 1, name, marks: [3, 1, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0], points: 40 * index }));
  for (const legs of [{}, { legs_to_win: 3 }, { legs_to_win: 3, sets_to_win: 2 }]) {
    Object.assign(game.practice.attributes, legs);
    const { sizes: usual } = await seen(game, [740, 360], { details: "normal" });
    for (const details of ["large", "very_large"]) {
      const { sizes, below } = await seen(game, [740, 360], { details });
      const told = `${JSON.stringify(legs)} ${details}: marks ${sizes.mark} of ${usual.mark}, per round ${sizes.rate}, ${below} px below the room`;
      assert.ok(sizes.mark >= usual.mark && sizes.rate >= sizes.mark && below <= 1, told);
    }
  }
});

drawn("a target keeps most of its size while a training plan runs", async () => {
  const { practice } = stateOf("around_the_clock", "the first step of a plan");
  const { drill } = stateOf("singles", "the second number");
  const checkout = stateOf("checkout", "a route").drill;
  for (const [game, least] of [[{ practice, drill }, 0.75], [{ practice, drill: checkout }, 0.5]]) {
    const normal = await seen(game, HD, { details: "normal" });
    for (const details of ["large", "very_large"]) {
      const { sizes, beyond } = await seen(game, HD, { details });
      assert.ok(sizes.target >= least * normal.sizes.target && beyond <= 8, `${game.drill.attributes.drill} ${details}: ${sizes.target} of ${normal.sizes.target}, ${beyond} px beyond`);
    }
  }
});

drawn("three players on a phone on its side read the same details, or none of them does", async () => {
  const game = stateOf("501", "a visit under way", { legs_to_win: 3, sets_to_win: 3 });
  const [score] = game.practice.attributes.scores;
  game.practice.attributes.scores = [null, 69, 109.8].map((average, index) => ({ ...score, player: index + 1, name: ["Alex", "Sam", "Kim"][index], remaining: 101, average, sets: 0, legs: 0 }));
  for (const [size, language] of [[667, 375], [740, 360], PHONE].flatMap((one) => [[one, "en"], [one, "de"]])) {
    const { kept, details } = await seen(game, size, { language });
    assert.equal(new Set(kept).size, 1, `${size}: ${kept} of ${details}`);
  }
});

drawn("very large details leave the score more than half of its size, and are about one and a half times as large or more", async () => {
  for (const more of [{ legs_to_win: 2 }, { legs_to_win: 2, sets_to_win: 1 }]) {
    const game = stateOf("501", "a visit under way", more);
    for (const score of game.practice.attributes.scores) {
      Object.assign(score, { legs: 1, average: 120 });
      if (more.sets_to_win) delete score.sets;
    }
    for (const size of [[667, 375], PHONE, [960, 540], HD, TV]) {
      for (const language of ["en", "de", "fr", "es", "nl", "pl"]) {
        const usual = (await seen(game, size, { details: "normal", language })).sizes;
        const { sizes, details } = await seen(game, size, { details: "very_large", language });
        const told = `${size} ${details[0]}: score ${sizes.score} of ${usual.score}, details ${sizes.detail} of ${usual.detail}`;
        assert.ok(sizes.score >= 0.58 * usual.score && sizes.detail >= 1.45 * usual.detail, told);
      }
    }
  }
});

drawn("very large details leave the score of two teams more than half of its size as well", async () => {
  const game = stateOf("301", "two teams", { names: ["Lea", "Mia", "Opa", "Uwe"], legs_to_win: 3, setup: { route: "T20 T20 T20", leave: 121 }, checkout: null });
  for (const score of game.practice.attributes.scores) Object.assign(score, { legs: 1, average: 60 });
  for (const size of [[768, 1024], PHONE, [740, 360], HD, TV]) {
    for (const language of ["en", "de"]) {
      const usual = (await seen(game, size, { details: "normal", language })).sizes;
      const { sizes, details } = await seen(game, size, { details: "very_large", language });
      const told = `${size} ${details[0]}: score ${sizes.score} of ${usual.score}, details ${sizes.detail} of ${usual.detail}, partners ${sizes.partner} of ${usual.partner}`;
      assert.ok(sizes.score >= 0.55 * usual.score && sizes.detail >= 1.45 * usual.detail && sizes.partner > usual.partner, told);
    }
  }
});

drawn("long names of partners on a dashboard stay as large as without the choice", async () => {
  const game = stateOf("301", "two teams", { names: ["Alexandra-Marie", "Maximilian der II.", "Wolfeschlegelstein", "Anna-Lena Müller"] });
  for (const size of [[390, 844], [360, 640]]) {
    const { sizes } = await seen(game, size, { full: false });
    assert.ok(sizes.partner >= 13, `${size}: ${sizes.partner}`);
  }
});

drawn("the facts of a training game stand whole below its target, without the choice too", async () => {
  for (const [kind, moment] of [["checkout", "a route"], ["treble_20", "the second round"]]) {
    for (const size of [HD, [1366, 768], PHONE, [932, 430]]) {
      for (const details of ["normal", "large"]) {
        const { beyond } = await seen(stateOf(kind, moment), size, { details, language: "de" });
        assert.ok(beyond <= 0, `${kind} ${size} ${details}: ${beyond} px beyond the room`);
      }
    }
  }
});
