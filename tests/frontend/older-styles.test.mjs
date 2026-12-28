// The styles of the cards in a browser without container queries, color-mix() and dynamic
// viewport units, such as that of an older Chromecast, whose browser comes with its
// firmware: Home Assistant Cast shows the scoreboard on the TV with it. There the scores
// stayed as small as the text around them, and then a full-height scoreboard lost them
// altogether (discussions #896 and #914), so the cards rewrite their styles for it.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, READY, loadCards, makeHass, mount, settle, window } from "./dom.mjs";

const { celebrationHtml, doublesHtml, doublesView } = await loadCards();
const { LegacyContainers, legacyCss, markedSelectors, plainColours, queryHolds, styles } = await import(
  "../../custom_components/homedarts/frontend/older-browsers.js"
);
const { PAGE_COLOURS_CSS } = await import("../../custom_components/homedarts/frontend/styles.js");

// A browser that answers no when asked for what is newer than it. happy-dom makes its CSS
// anew at every look, so the browser gets one of its own until the test ends.
function olderBrowser(t, lacks = /container|color-mix|dvh/) {
  const descriptor = Object.getOwnPropertyDescriptor(window, "CSS");
  const css = window.CSS;
  const supports = (...question) => (lacks.test(question.join(" ")) ? false : css.supports(...question));
  Object.defineProperty(window, "CSS", { configurable: true, value: { supports } });
  const restore = () => Object.defineProperty(window, "CSS", descriptor);
  t.after(restore);
  return restore;
}

// Looks after the containers of a shadow root, its observers recorded.
function watched(t, html) {
  const observed = [];
  const unobserved = [];
  let resize;
  const original = window.ResizeObserver;
  window.ResizeObserver = class {
    constructor(callback) {
      resize = callback;
    }

    observe(element) {
      observed.push(element);
    }

    unobserve(element) {
      unobserved.push(element);
    }
  };
  t.after(() => {
    window.ResizeObserver = original;
  });
  const host = document.createElement("div");
  document.body.append(host);
  const root = host.attachShadow({ mode: "open" });
  const containers = new LegacyContainers(root);
  root.innerHTML = html;
  return { root, containers, observed, unobserved, resize: () => resize([]) };
}

// The computed styles of the elements, by their class: the type of container and the box.
function computed(t, boxes) {
  t.mock.method(window, "getComputedStyle", (element) => {
    const box = boxes[element.className] ?? { type: "none" };
    return {
      getPropertyValue: (name) => (name === "--ad-container" ? ` ${box.type}` : ""),
      paddingLeft: "10px",
      paddingRight: "10px",
      paddingTop: "5px",
      paddingBottom: "5px",
      fontSize: `${box.em ?? 16}px`,
    };
  });
  for (const [name, box] of Object.entries(boxes)) {
    for (const element of document.querySelectorAll("div")) {
      const root = element.shadowRoot;
      for (const one of root ? root.querySelectorAll(`.${name}`) : []) {
        Object.defineProperty(one, "clientWidth", { value: box.width, configurable: true });
        Object.defineProperty(one, "clientHeight", { value: box.height, configurable: true });
      }
    }
  }
}

// What a selector of a mark looks like in the rewritten styles.
const MARK = (mark) => `[data-cq~="${mark}"]`;
const escaped = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const markOf = (css, selector) => new RegExp(`\\[data-cq~="(q\\d+)"\\] ${escaped(selector)}`).exec(css)?.[1];

test("the styles stay as they are in a browser with container queries and color-mix()", () => {
  // A container query of the cards, as every browser at their floor reads it.
  const css = ".root { container-type: inline-size; } @container (max-width: 560px) { .big { font-size: 4cqi; } }";
  assert.equal(styles(css), css);
});

test("a container that no element of the card is waits for one", (t) => {
  // Before the styles of any card named a container.
  const { containers } = watched(t, "<div class='plain'></div>");
  containers.update();
  assert.equal(containers.watched.size, 0);
});

test("a browser without inset gets the four sides", () => {
  const sides = (value) => legacyCss(`.a { color: red; inset: ${value} }`).match(/top:.*/)[0].replace(/\}/g, "").trim();
  assert.equal(sides("0"), "top: 0; right: 0; bottom: 0; left: 0");
  assert.equal(sides("5cqh 4cqw"), "top: calc(5 * var(--ad-cqh, 1vh)); right: calc(4 * var(--ad-cqw, 1vw)); bottom: calc(5 * var(--ad-cqh, 1vh)); left: calc(4 * var(--ad-cqw, 1vw))");
  assert.equal(sides("1px 2px 3px"), "top: 1px; right: 2px; bottom: 3px; left: 2px");
  assert.equal(sides("0 0 0 auto"), "top: 0; right: 0; bottom: 0; left: auto");
  // Its other meanings stay, and so does a style with a name of its own.
  const other = ".b { box-shadow: inset 0 0 2px red; clip-path: inset(0 1px); --inset: 2px; inset-inline: 0;";
  assert.ok(legacyCss(`${other} }`).includes(other));
});

test("container units become shares of the size of the container", () => {
  const css = legacyCss(`
    /* A comment, { with braces }, goes. */
    .big { font-size: clamp(20px, 12cqi, 90px); margin: -2cqh 0; width: 50cqmin; height: 10cqmax; padding: 1cqw .5cqb; }
  `);
  assert.doesNotMatch(css, /\dcq(?:i|w|h|b|min|max)\b|comment/);
  for (const part of [
    "clamp(20px, calc(12 * var(--ad-cqw, 1vw)), 90px)",
    "calc(-2 * var(--ad-cqh, 1vh)) 0",
    "calc(50 * min(var(--ad-cqw, 1vw), var(--ad-cqh, 1vh)))",
    "calc(10 * max(var(--ad-cqw, 1vw), var(--ad-cqh, 1vh)))",
    "calc(1 * var(--ad-cqw, 1vw)) calc(.5 * var(--ad-cqh, 1vh))",
  ]) {
    assert.ok(css.includes(part), part);
  }
  // Nothing passes the mark of a container on to an element that only looks like one.
  assert.ok(css.startsWith("* { --ad-container: none; }"));
});

test("a container passes its size to its children and is marked as one", () => {
  const css = legacyCss(`
    .root { container-type: inline-size; height: 100%; }
    .scoreboard.full .main { flex: 1 1 0; container-type: size; overflow-y: auto; }
  `);
  assert.doesNotMatch(css, /container-type/);
  assert.match(css, /\.root \{[^}]*height: 100%;[^}]*--ad-container: inline-size; \}/);
  assert.ok(css.includes(".root > *, .root::before, .root::after { --ad-cqw: var(--ad-cqw-own); }"));
  // A container of both sizes keeps its contents from growing it, as container-type does.
  assert.match(css, /\.scoreboard\.full \.main \{[^}]*overflow-y: auto;[^}]*--ad-container: size; contain: size; \}/);
  assert.ok(
    css.includes(
      ".scoreboard.full .main > *, .scoreboard.full .main::before, .scoreboard.full .main::after" +
        " { --ad-cqw: var(--ad-cqw-own); --ad-cqh: var(--ad-cqh-own); }"
    )
  );
});

test("the rules of a container query apply below a container with its mark", () => {
  const css = legacyCss(`
    @container (max-width: 561px) { .players .big, .name { font-size: 20px; } }
    @container (min-width: 301px) { @container (max-height: 15em) { .a > .b { color: red; } } }
    @media (orientation: landscape) {
      .side { container-type: inline-size; }
      @container (max-width: 401px) { .x { color: blue; } }
    }
    @keyframes pulse { 0% { opacity: 0; } 100% { opacity: 1; } }
    @container (max-width: 201px) { :host(.wide) .c + .d, .e:not(.f .g), [data-h="i, j"] > .k { color: green; } }
  `);
  assert.doesNotMatch(css, /@container/);
  // The mark goes before each compound below a descendant combinator and onto each one
  // above the subject, wherever the container is.
  const narrow = MARK(markOf(css, ".name"));
  assert.ok(
    css.includes(
      `${narrow} .players .big, .players${narrow} .big, .players ${narrow} .big, ${narrow} .name { font-size: 20px; }`
    )
  );
  // Two queries, one inside the other, hold together.
  const both = MARK(markOf(css, ".a > .b"));
  assert.ok(css.includes(`${both} .a > .b, .a${both} > .b { color: red; }`));
  assert.notEqual(both, narrow);
  // A container query inside a media query stays inside it.
  const side = MARK(markOf(css, ".x"));
  assert.match(css, new RegExp(`@media \\(orientation: landscape\\) \\{[^@]*\\.side > \\*[^@]*${escaped(side)} \\.x`));
  assert.ok(css.includes("@keyframes pulse { 0% { opacity: 0; } 100% { opacity: 1; } }"));
  // The host stays outside, and a sibling is no container of its neighbour.
  const small = MARK(markOf(css, ".e:not(.f .g)"));
  assert.ok(
    css.includes(
      `:host(.wide) ${small} .c + .d, ${small} .e:not(.f .g), ${small} [data-h="i, j"] > .k, [data-h="i, j"]${small} > .k`
    )
  );
  // The same query keeps its mark.
  assert.equal(markOf(legacyCss("@container (max-width: 561px) { .z { color: red; } }"), ".z"), markOf(css, ".name"));
});

test("styles rewrite once, and a rule without its end runs to the end", () => {
  const css = ".a { color: red";
  assert.equal(legacyCss(css), legacyCss(css));
  assert.ok(legacyCss(css).includes(".a { color: red}"));
  assert.equal(markedSelectors(".a", "q0"), '[data-cq~="q0"] .a');
});

test("a container query holds by the size of its container", () => {
  const part = (text) => /^\((min|max)-(width|height):\s*(\d*\.?\d+)(px|em)\)$/.exec(text);
  const box = { width: 600, height: 400, em: 20 };
  assert.equal(queryHolds([part("(min-width: 600px)"), part("(max-height: 20em)")], box), true);
  assert.equal(queryHolds([part("(max-width: 599.98px)")], box), false);
  assert.equal(queryHolds([part("(min-height: 20.5em)")], box), false);
  // A height only where the container has one, and a condition the cards don't write never.
  assert.equal(queryHolds([part("(max-height: 900px)")], { ...box, height: null }), false);
  assert.equal(queryHolds([null], box), false);
});

test("a colour mixed with color-mix() becomes the colour that weighs more", () => {
  const plain = plainColours(`
    /* A comment that names color-mix() goes. */
    .a { color: color-mix(in srgb, var(--a) 70%, transparent); background: color-mix(in srgb, #fff 20%, var(--b)); }
    .b { color: color-mix(in srgb, red, blue 30%); border-color: color-mix(in srgb, red, blue 80%); fill: color-mix(in srgb, red, blue); }
    .c { color: color-mix(in srgb, color-mix(in srgb, red 10%, blue) 60%, white); }
    @supports not (color: color-mix(in srgb, red, blue)) { :host { --ad-ok-text: green; } }
  `);
  assert.doesNotMatch(plain, /color-mix/);
  for (const part of [
    ".a { color: var(--a); background: var(--b); }",
    ".b { color: red; border-color: blue; fill: red; }",
    ".c { color: blue; }",
    // The plain colours the cards keep for such a browser hold there.
    "@media all { :host { --ad-ok-text: green; } }",
  ]) {
    assert.ok(plain.includes(part), part);
  }
  assert.equal(plainColours(".d { color: red; }"), ".d { color: red; }");
});

test("an older browser gets the styles of the scoreboard without container queries, color-mix() and dvh", (t) => {
  let restore = olderBrowser(t);
  const card = mount("homedarts-scoreboard-card", makeHass({ states: READY }), { full_height: true });
  const css = $(card, "style").textContent;
  assert.doesNotMatch(css, /@container|\dcq(?:i|w|h|b|min|max)\b|color-mix\(|\ddvh\b/);
  assert.match(css, /--ad-container: size; contain: size;/);
  // The full height that the scores share, in a unit that such a browser knows.
  assert.match(css, /\.scoreboard\.full \{[^}]*height: calc\(100vh - var\(--ad-taken\)\);\s*\}/);
  assert.ok(card._containers instanceof LegacyContainers);
  // Each part of the change, alone.
  const sample = ".a { color: color-mix(in srgb, red 60%, blue); font-size: 2cqi; height: calc(100dvh - var(--b)); }";
  restore();
  restore = olderBrowser(t, /color-mix/);
  assert.equal(styles(sample), ".a { color: red; font-size: 2cqi; height: calc(100dvh - var(--b)); }");
  restore();
  restore = olderBrowser(t, /container/);
  assert.ok(
    styles(sample).includes(
      "color: color-mix(in srgb, red 60%, blue); font-size: calc(2 * var(--ad-cqw, 1vw)); height: calc(100dvh - var(--b));"
    )
  );
  restore();
  olderBrowser(t, /dvh/);
  assert.equal(styles(sample), ".a { color: color-mix(in srgb, red 60%, blue); font-size: 2cqi; height: calc(100vh - var(--b)); }");
});

test("in an older browser the player at the board keeps a mark of their own", (t) => {
  // Its tint of the accent weighs too little to stay there (discussion #931), so their
  // name takes the accent, with a bar; a newer browser skips those rules.
  const style = (type) => $(mount(type, makeHass({ states: READY })), "style").textContent;
  const scoreboard = /\{\s*\.cricket thead th\.active, \.scorecard thead th\.now \{\s*color: var\(--ad-accent-text\); box-shadow: inset 0 -\.2em 0 var\(--ad-accent\);\s*\}\s*\}/;
  const live = [
    ".player-score.active { box-shadow: inset 3px 0 0 var(--ad-accent); }",
    ".player-score.active .who, .cricket thead th.active { color: var(--ad-accent-text); }",
    ".cricket thead th.active { box-shadow: inset 0 -3px 0 var(--ad-accent); }",
  ];
  const question = String.raw`@supports not \(color: color-mix\(in srgb, red, blue\)\) `;
  assert.match(style("homedarts-scoreboard-card"), new RegExp(question + scoreboard.source));
  olderBrowser(t);
  const older = style("homedarts-scoreboard-card");
  assert.match(older, new RegExp(String.raw`@media all ` + scoreboard.source));
  assert.match(older, /\.cricket \.active \{ background: transparent; \}/);
  const card = style("homedarts-card");
  for (const rule of live) {
    assert.ok(card.includes(rule), rule);
  }
});

test("a dynamic viewport unit becomes the static one in a browser without them", (t) => {
  // A value with a custom property is void there as a whole, the vh before it too.
  const css = ".a { height: calc(100dvh - var(--b)); max-height: calc(80svh - 2px); width: 50lvw; min-width: 3.5dvmin; }";
  assert.equal(styles(css), css);
  olderBrowser(t, /dvh/);
  assert.equal(
    styles(css),
    ".a { height: calc(100vh - var(--b)); max-height: calc(80vh - 2px); width: 50vw; min-width: 3.5vmin; }"
  );
  // Only a unit after a number: a class or a property of that name stays.
  assert.equal(styles(".dvh { --svh: 1; }"), ".dvh { --svh: 1; }");
});

test("the confetti flies as far in an older browser", (t) => {
  // How far a piece flies, a share of the scoreboard's width, in a unit that the browser knows.
  assert.match(celebrationHtml("max", 1), /--r:26cqi;/);
  olderBrowser(t, /container/);
  const html = celebrationHtml("max", 1);
  assert.match(html, /--r:calc\(26 \* var\(--ad-cqw, 1vw\)\);/);
  assert.doesNotMatch(html, /\dcqi/);
});

test("a card keeps the sizes and the marks of its containers", async (t) => {
  // The selectors of these containers, and their queries, as the styles of a card name them.
  const sample = legacyCss(`
    .outer { container-type: size; }
    .inner, .deep, .plain { container-type: inline-size; }
    @container (max-width: 590px) { .leaf { color: red; } }
    @container (min-height: 20em) { .leaf { color: blue; } }
  `);
  const { root, containers, observed, unobserved, resize } = watched(
    t,
    "<div class='outer'><div class='inner'><div class='deep'><span class='leaf'></span></div></div><div class='plain'></div></div>"
  );
  computed(t, {
    outer: { type: "size", width: 620, height: 410, em: 20 },
    inner: { type: "inline-size", width: 320, height: 200 },
    deep: { type: "inline-size", width: 220, height: 100 },
  });
  await settle();
  const [outer, inner, deep, plain] = ["outer", "inner", "deep", "plain"].map((name) => root.querySelector(`.${name}`));
  const own = (element, name) => element.style.getPropertyValue(name);
  // The outer one has no container above it: its own size, and the units of its own
  // properties are shares of the screen.
  assert.equal(own(outer, "--ad-cqw-own"), "6px");
  assert.equal(own(outer, "--ad-cqh-own"), "4px");
  assert.equal(own(outer, "--ad-cqw"), "");
  assert.equal(own(outer, "--ad-cqh"), "");
  const [narrow, tall] = [...sample.matchAll(/\[data-cq~="(q\d+)"\] \.leaf/g)].map((match) => match[1]);
  const marks = (element) => element.getAttribute("data-cq").split(" ");
  assert.ok(marks(outer).includes(tall));
  assert.ok(!marks(outer).includes(narrow));
  // One of a single size takes the height of the next container of both sizes above it.
  assert.equal(own(inner, "--ad-cqw-own"), "3px");
  assert.equal(own(inner, "--ad-cqh-own"), "");
  assert.equal(own(inner, "--ad-cqw"), "6px");
  assert.equal(own(inner, "--ad-cqh"), "4px");
  assert.equal(own(deep, "--ad-cqw"), "3px");
  assert.equal(own(deep, "--ad-cqh"), "4px");
  assert.ok(marks(inner).includes(narrow));
  assert.ok(!marks(inner).includes(tall));
  // An element that only matches the selector of a container is none.
  assert.equal(plain.getAttribute("data-cq"), null);
  // The card watches its own size from the start: drawn before it is on the page, as when
  // the dashboard loads, it has no sizes until then, and no change of its parts follows.
  assert.deepEqual(observed, [root.host, outer, inner, deep]);

  // A new size changes nothing that stayed, and a container that leaves is let go.
  const marked = t.mock.method(outer, "setAttribute");
  resize();
  await settle();
  assert.deepEqual(
    marked.mock.calls.filter((call) => call.arguments[0] === "data-cq"),
    []
  );
  deep.remove();
  await settle();
  assert.deepEqual(unobserved, [deep]);
  // The changes of a moment make one update.
  const update = t.mock.method(containers, "update");
  containers.later();
  containers.later();
  await settle();
  assert.equal(update.mock.callCount(), 1);
});

test("in an older browser a double hit but never aimed at has the accent itself", (t) => {
  const view = doublesView({ state: "D7", attributes: { attempts: 0, hits: 0, doubles: [], landed: { D7: 2, D3: 1 } } });
  const ui = {
    t: (key) => key,
    format: (value) => String(value),
    percent: (value) => `${value} %`,
    label: (key) => key,
  };
  assert.match(doublesHtml(view, ui).list, /--c:color-mix\(in srgb, var\(--ad-accent\) 63%, transparent\)/);
  olderBrowser(t, /color-mix/);
  const { list, ring } = doublesHtml(view, ui);
  assert.doesNotMatch(`${list}${ring}`, /color-mix/);
  assert.match(list, /<i style="width:50%;background:var\(--ad-accent\)">/);
  assert.match(ring, /style="fill:var\(--ad-accent\)"/);
});

test("without mixed colours, Sound & show keeps the lines of the theme without a skin", () => {
  const plain = plainColours(PAGE_COLOURS_CSS);
  assert.doesNotMatch(plain, /color-mix/);
  // The last rule for the page counts: void without a skin, so that the theme's own value holds.
  assert.equal([...plain.matchAll(/--ad-words-line: ([^;]+);/g)].at(-1)[1], "var(--ad-own-words)");
});
