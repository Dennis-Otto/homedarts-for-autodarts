// The keys below the numbers of the pad as a browser lays them out, which alone knows how wide a word is: while a dart
// is corrected, Delete dart and Cancel stand beside 25, Bull and the miss, in every language and on small screens.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";

import { browserAt, openBrowser, serve } from "../../docs/playground/check-skin.mjs";
import { noBrowser, siteIn } from "./check-site.mjs";

const scratch = mkdtempSync(join(tmpdir(), "pad-layout-"));
const GAMES = JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf8"));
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
  // The keys while the third dart of a visit is corrected: whose words don't fit, and how much is out of sight.
  correct: async ({ recorded, language, view }) => {
    const { Board, Games, hassOf } = homedartsTest;
    const move = new Games({ 501: recorded }).moves("501").find(({ beds }) => beds.length === 3);
    const board = new Board("board", "Dartboard");
    const card = document.createElement("homedarts-scoreboard-card");
    card.setConfig({ type: "custom:homedarts-scoreboard-card", device_id: "board", lobby: false, voice: false, moments: "off", tricks: "off", full_height: true });
    card.hass = hassOf([board], [board.states(move)], { language });
    card.layout = "panel";
    card.toggleAttribute("alone", true);
    document.body.replaceChildren(card);
    card.shadowRoot.querySelector('[data-dart="3"]').click();
    card.shadowRoot.querySelector(`[data-pad="${view}"]`)?.click();
    await document.fonts.ready;
    await new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve)));
    const keys = [...card.shadowRoot.querySelectorAll(".pad-extra button")];
    const pad = card.shadowRoot.querySelector(".pad-area");
    const words = (key) => {
      const range = document.createRange();
      range.selectNodeContents(key);
      return range.getBoundingClientRect();
    };
    // Beside the words there is a gap of 2 px at least; above and below, a line has some of its own.
    const out = (key) => {
      const [box, text] = [key.getBoundingClientRect(), words(key)];
      return Math.max(box.left - text.left + 2, text.right - box.right + 2, box.top - text.top - 1, text.bottom - box.bottom - 1);
    };
    const last = keys.at(-1).getBoundingClientRect();
    const bin = card.shadowRoot.querySelector(".pad .bin");
    const line = document.createRange();
    line.selectNodeContents(bin.nextSibling);
    const [first] = [...line.getClientRects()].filter(({ width }) => width > 6);
    return {
      keys: keys.length,
      // The bin stands before its words, on their line.
      beside: bin.getBoundingClientRect().bottom > first.top + 4 && bin.getBoundingClientRect().right <= first.right,
      over: keys.filter((key) => out(key) > 0).map((key) => `${key.textContent.trim()} ${Math.round(out(key))}`),
      wide: document.documentElement.scrollWidth - innerWidth,
      hidden: pad.scrollHeight - pad.clientHeight,
      // What the last row leaves free on its right.
      free: Math.round(keys[0].parentElement.getBoundingClientRect().right - last.right),
      // The beds of the dartboard, where one taps on it.
      beds: card.shadowRoot.querySelector(".pad-board .face")?.getBoundingClientRect().width ?? 0,
    };
  },
};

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

test("every word stays on its key while a dart is corrected", { skip: noBrowser, timeout: 60000 }, async () => {
  for (const [width, height] of [[360, 640], [360, 780], [390, 844], [430, 932], [667, 375], [740, 360], [812, 375], [844, 390], [915, 412], [932, 430], [1024, 600], [768, 1024], [1280, 720], [1280, 800], [1920, 1080]]) {
    await browser.size({ width, height });
    for (const language of ["de", "en", "es", "fr", "nl", "pl"]) {
      for (const view of ["keys", "board"]) {
        const { keys, beside, over, wide, hidden, free, beds } = await browser.run(inPage.correct, { recorded: GAMES[501], language, view });
        const where = `${width}x${height} ${language} ${view}`;
        assert.deepEqual([over, beside], [[], true], where);
        assert.ok(wide <= 0 && hidden <= 0 && free <= 1, `${where}: ${wide} px too wide, ${hidden} px out of sight, ${free} px free`);
        assert.equal(keys, view === "keys" ? 5 : 2);
        assert.ok(view === "keys" ? beds === 0 : beds > 100, `${where}: the dartboard is ${beds} px wide`);
      }
    }
  }
});
