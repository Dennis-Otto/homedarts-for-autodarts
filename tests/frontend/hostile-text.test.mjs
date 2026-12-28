// The check for hostile text itself, any few texts of any view, the dashboard and the editors;
// hostile.mjs says what these tests look for and why.
import assert from "node:assert/strict";
import { test } from "node:test";

import * as fc from "fast-check";

import { settle, window } from "./dom.mjs";
import {
  CARDS,
  DOUBLER,
  PAYLOADS,
  POLYGLOT,
  RECORDING,
  configs,
  dashboardStrategy,
  escapeHtml,
  hassOf,
  hostile,
  label,
  last,
  markup,
  scenariosOf,
  show,
  shown,
  texts,
  textsOf,
} from "./hostile.mjs";

const SCENARIOS = await scenariosOf();

test("the check finds markup that a text made in every place a card writes text", () => {
  const places = {
    text: (value) => `<p>${value}</p>`,
    "double-quoted attribute": (value) => `<p title="${value}"></p>`,
    "single-quoted attribute": (value) => `<p title='${value}'></p>`,
    "unquoted attribute": (value) => `<p title=${value}></p>`,
    link: (value) => `<a href="${value}">more</a>`,
    style: (value) => `<style>p { color: ${value}; }</style>`,
    title: (value) => `<svg><title>${value}</title></svg>`,
    option: (value) => `<select><option>${value}</option></select>`,
    "text field": (value) => `<textarea>${value}</textarea>`,
  };
  const found = (html) => {
    const part = document.createElement("div");
    part.innerHTML = html;
    return markup(part);
  };
  for (const [place, write] of Object.entries(places)) {
    assert.deepEqual(found(write(POLYGLOT)), ["<svg onload>"], place);
    // Escaped, the payloads stay text, in quotes: a space ends an unquoted attribute, and a
    // link needs more than escaping, as pictureUrl checks the address of a picture.
    for (const payload of PAYLOADS) {
      if (!["link", "unquoted attribute"].includes(place)) {
        assert.deepEqual(found(write(escapeHtml(payload))), [], `${payload} in a ${place}`);
      }
    }
  }
  assert.deepEqual(found(places["unquoted attribute"](escapeHtml("x data-hostile=1"))), ["<p data-hostile>"]);
  assert.deepEqual(found(places.link(escapeHtml("javascript:alert(1)"))), ['<a href="javascript:">']);
});

test("every card has its views from the recording, and the scoreboard one of each game", async () => {
  for (const type of Object.keys(CARDS)) {
    assert.ok(SCENARIOS.filter((scenario) => scenario.type === type && "step" in scenario).length >= 2, type);
  }
  const steps = SCENARIOS.filter(({ type }) => type === "homedarts-scoreboard-card").map(({ step }) => step);
  const chapters = RECORDING.chapters.map(({ step }) => step);
  for (const [index, start] of chapters.entries()) {
    const end = chapters[index + 1] ?? RECORDING.steps.length;
    assert.ok(steps.some((step) => step >= start && step < end), RECORDING.chapters[index].key);
  }
  // The fixtures show what they are for.
  const views = {
    "team match": ["homedarts-scoreboard-card", ".player .members"],
    killer: ["homedarts-scoreboard-card", ".big.lives"],
    "round robin": ["homedarts-scoreboard-card", ".standings"],
    "board PC": ["homedarts-status-card", ".camera.problem"],
    groups: ["homedarts-scoreboard-card", ".groups .group .standings"],
    golf: ["homedarts-scoreboard-card", ".scorecard"],
    "bull-off": ["homedarts-scoreboard-card", ".player.winner .details-line"],
    "training game": ["homedarts-scoreboard-card", ".route-line .bed"],
    "typed scores": ["homedarts-scoreboard-card", '.segmented.view [data-pad="score"]'],
    "idle panel 0": ["homedarts-scoreboard-card", '.idle-panel[data-panel="leaderboard"] .ranking'],
    "idle panel 1": ["homedarts-scoreboard-card", '.idle-panel[data-panel="records"] .records'],
    "idle panel 2": ["homedarts-scoreboard-card", '.idle-panel[data-panel="today"] .goal'],
    "idle panel 3": ["homedarts-scoreboard-card", '.idle-panel[data-panel="last_match"] .result'],
    "idle panel 4": ["homedarts-scoreboard-card", '.idle-panel[data-panel="clock"] .clock'],
    history: ["homedarts-training-card", ".visit-bar:not(.empty)"],
    aim: ["homedarts-training-card", ".heat-layer .aim-best"],
  };
  const showing = async ({ type, config, world, wait }, selector, name) => {
    const card = await show(type, config, world, null, wait);
    // The aim map comes from a computation of its own.
    for (let round = 0; round < 50 && !card.shadowRoot.querySelector(selector); round += 1) await settle();
    assert.ok(card.shadowRoot.querySelector(selector), `${name}: ${selector}`);
    card.remove();
  };
  for (const [name, [type, selector]] of Object.entries(views)) {
    await showing(SCENARIOS.find((scenario) => scenario.type === type && scenario.name === name), selector, name);
  }
  // The options for one player show the darts and the doubles of the player.
  const options = {
    "homedarts-training-card": [{ mode: "positions" }, ".heat-layer .position"],
    "homedarts-doubles-card": [{ player: DOUBLER }, ".double"],
  };
  for (const [type, [option, selector]] of Object.entries(options)) {
    const [key, value] = Object.entries(option)[0];
    const config = configs(type).find((each) => each[key] === value);
    await showing({ type, config, world: last }, selector, `${type} with ${JSON.stringify(config)}`);
  }
  // The persons lend the players their pictures, on the scoreboard and the players card.
  for (const type of ["homedarts-scoreboard-card", "homedarts-players-card"]) {
    const linked = (scenario) => scenario.type === type && scenario.name === "linked persons";
    const { config, world } = SCENARIOS.find(linked);
    const card = await show(type, config, world);
    assert.ok(card.shadowRoot.querySelector("img.avatar[src^='/api/image/serve/']"), type);
    card.remove();
  }
});

test("any few texts of any view are hostile", async () => {
  const cases = [];
  for (const scenario of SCENARIOS) cases.push({ scenario, positions: await textsOf(scenario) });
  // A failure names the view by its number, the texts by their paths.
  await fc.assert(
    fc.asyncProperty(
      fc
        .nat({ max: cases.length - 1 })
        .chain((view) =>
          fc.tuple(
            fc.constant(view),
            fc.subarray(cases[view].positions, { minLength: 1, maxLength: 6 }),
            fc.constantFrom(...PAYLOADS),
            fc.boolean()
          )
        ),
      async ([view, positions, payload, after]) => {
        const { scenario } = cases[view];
        const world = hostile(scenario, positions, payload, after);
        assert.deepEqual(await shown({ ...scenario, ...world }), [], label(scenario));
      }
    ),
    { numRuns: 200 }
  );
});

// The dashboard and the editors ----------------------------------------------------------

// Every field of a form, also those inside grids and expandable sections.
const formFields = (schema) => schema.flatMap((field) => (field.schema ? formFields(field.schema) : [field]));

test("the dashboard of the strategy hands hostile names only to cards that keep them text", async () => {
  const positions = texts(last.devices, ["devices"]);
  for (const [index, payload] of PAYLOADS.entries()) {
    const { world, config } = hostile({ world: last, config: { title: payload } }, positions, payload, index % 2 === 1);
    const cards = [];
    const collect = (value) => {
      if (Array.isArray(value)) value.forEach(collect);
      if (!value || typeof value !== "object" || Array.isArray(value)) return;
      if (String(value.type).startsWith("custom:homedarts-")) cards.push(value);
      // A markdown card would show its content as markup.
      if (value.type === "markdown") assert.ok(!value.content.includes(payload), value.content);
      Object.values(value).forEach(collect);
    };
    collect(dashboardStrategy(hassOf(world), config));
    assert.deepEqual(new Set(cards.map(({ type }) => type.slice("custom:".length))), new Set(Object.keys(CARDS)));
    for (const { type, ...options } of cards) {
      const card = { type: type.slice("custom:".length), config: options, world };
      assert.deepEqual(await shown(card), [], `${card.type} of the dashboard: ${payload}`);
    }
  }
});

test("the editors hand hostile text to the form of Home Assistant as data and make no markup", async () => {
  // Home Assistant's form, which draws its fields from the schema and the data.
  if (!customElements.get("ha-form")) customElements.define("ha-form", class extends window.HTMLElement {});
  const games = Object.values(last.states).find((state) => state.entity_id.endsWith("_practice_game"));
  for (const payload of PAYLOADS) {
    const { world, config } = hostile(
      { world: last, config: { title: payload, device_id: RECORDING.device.id } },
      [...texts(games, ["states", games.entity_id]), ...texts(last.devices, ["devices"])],
      payload,
      false
    );
    const editor = await customElements.get("ll-strategy-dashboard-homedarts").getConfigElement();
    editor.setConfig(config);
    editor.hass = hassOf(world);
    document.body.append(editor);
    await settle();
    assert.deepEqual(
      [...editor.children].map((child) => child.localName),
      ["ha-form"]
    );
    assert.deepEqual(markup(editor), []);
    assert.equal(editor.querySelector("ha-form").data.title, payload);
    editor.remove();
    // A card's form refuses an option it cannot offer with a message, which Home Assistant
    // shows as text, with the option written as JSON in it.
    const forms = new Map();
    for (const type of Object.keys(CARDS)) forms.set(type, await customElements.get(type).getConfigForm());
    const choices = [...forms].flatMap(([type, form]) => {
      const fields = formFields(form.schema).filter(
        ({ name, selector }) => selector?.select && !selector.select.custom_value && name !== "skin"
      );
      return fields.map((field) => [type, form, field]);
    });
    assert.ok(new Set(choices.map(([type]) => type)).size >= 4);
    for (const [type, form, field] of choices) {
      assert.throws(
        () => form.assertConfig({ [field.name]: payload }),
        (error) => error instanceof Error && error.message.includes(JSON.stringify(payload)),
        `${type} ${field.name}`
      );
    }
  }
});
