// ui.html of a skin, which makes every value safe, and the way in which what shows is brought
// up to date with it. Both ran in real browsers with 20,000 random trees before; here, happy-dom
// keeps what they are for.
import assert from "node:assert/strict";
import { test } from "node:test";

import { window } from "./dom.mjs";

const { bringUpToDate, escapeText, Html, render, templates } = await import(
  "../../custom_components/homedarts/frontend/skins/html.js"
);

const hints = [];
const { html, raw } = templates((text) => hints.push(text));
const written = (made) => {
  assert.ok(made instanceof Html);
  return String(made);
};

test("every value is escaped, whatever it is put into", () => {
  const name = `<b onclick="x">Kim & 'Lea'</b>`;
  const safe = "&lt;b onclick=&quot;x&quot;&gt;Kim &amp; &#39;Lea&#39;&lt;/b&gt;";
  assert.equal(escapeText(name), safe);
  assert.equal(escapeText(null) + escapeText(undefined), "");
  assert.equal(written(html`<p title="${name}">${name}</p>`), `<p title="${safe}">${safe}</p>`);
  assert.equal(written(html`<!-- ${name} --><p></p>`), `<!-- ${safe} --><p></p>`);
  // The author hears once that the tags show as text.
  assert.match(hints.splice(0).join(), /^a text with tags shows as text, unless ui\.html is before it: <b onclick/);
});

test("an attribute without quotes gets them, so that a name with a space ends nothing", () => {
  const key = "a b onload=x";
  assert.equal(written(html`<p data-key=${key} class=on>${1}</p>`), `<p data-key="a b onload=x" class="on">1</p>`);
  assert.equal(written(html`<p class=a-${"b"}-c>1</p>`), `<p class="a-b-c">1</p>`);
  assert.equal(written(html`<img src=${"a"}/>`), `<img src="a"/>`);
  assert.equal(written(html`<img alt = ${"a"} hidden>`), `<img alt = "a" hidden>`);
  assert.equal(written(html`<p class='${"a"}' id=x>`), `<p class='a' id="x">`);
  assert.equal(written(html`<input value=>`), `<input value=>`);
  // A < that begins no tag is a text, and one in a comment as well.
  assert.equal(written(html`1 < ${2} <!-- <p a=${3} --> <p b=${4}>`), `1 < 2 <!-- <p a=3 --> <p b="4">`);
  // Also the name of an element can be a value.
  assert.equal(written(html`<${"b"} class=${"x"}>1</${"b"}>`), `<b class="x">1</b>`);
  // The places of a template are read once.
  const row = (value) => html`<i a=${value}></i>`;
  assert.equal(written(row(1)) + written(row(2)), `<i a="1"></i><i a="2"></i>`);
  assert.deepEqual(hints, []);
});

test("HTML goes in as it is, a list one after the other, and nothing where there is nothing", () => {
  const rows = [1, 2].map((value) => html`<li>${value}</li>`);
  assert.equal(written(html`<ul>${rows}${null}${false}${[]}${0}${""}${true}</ul>`), "<ul><li>1</li><li>2</li>0true</ul>");
  assert.equal(written(html`<ul>${raw("<li>3</li>")}</ul>`), "<ul><li>3</li></ul>");
  assert.equal(written(raw(null)), "");
  // In an attribute, HTML is a text like any other.
  assert.equal(written(html`<p title="${raw("<b>")}"></p>`), `<p title="&lt;b&gt;"></p>`);
  assert.deepEqual(hints, []);
});

test("undefined and NaN are nothing that somebody wanted to show", () => {
  assert.equal(written(html`<p>${undefined}</p>`), "<p></p>");
  assert.equal(written(html`<p>${Number.NaN}</p>`), "<p>NaN</p>");
  assert.deepEqual(hints.splice(0), ["undefined was put into HTML, after: <p>", "NaN was put into HTML, after: <p>"]);
});

test("a call without a template is an error that says what to do", () => {
  for (const wrong of ["<b>", ["<b>"], undefined]) assert.throws(() => html(wrong), /ui\.html is a tag: write ui\.html`/);
  assert.throws(() => render(window.document.createElement("div"), "<b>"), /ui\.render takes HTML of ui\.html/);
});

// What shows ------------------------------------------------------------------------------

const show = (element, text) => render(element, new Html(text));
const box = (text = "") => {
  const element = window.document.createElement("div");
  if (text) show(element, text);
  return element;
};

test("what is the same stays, and only what is new comes", () => {
  const live = box(`<h1 class="a">501</h1><!--x--><p>Alex</p>`);
  const [title, name] = live.children;
  const word = name.firstChild;
  show(live, `<h1 class="b">501</h1><!--y--><p>Kim</p><p>Sam</p>`);
  assert.equal(live.innerHTML, `<h1 class="b">501</h1><!--y--><p>Kim</p><p>Sam</p>`);
  assert.deepEqual([live.children[0] === title, live.children[1] === name, name.firstChild === word], [true, true, true]);
  show(live, `<h2>501</h2>`);
  assert.equal(live.innerHTML, "<h2>501</h2>");
});

test("data-key ties an element to a thing, wherever it moves", () => {
  const tiles = (...keys) => keys.map((key) => `<div data-key="${key}">${key}</div>`).join("");
  const live = box(tiles("a", "b", "c"));
  const [a, b, c] = live.children;
  show(live, `<i></i>${tiles("c", "a")}`);
  assert.deepEqual([...live.children].slice(1), [c, a]);
  // Who is gone goes first, so whoever stood behind keeps the element.
  show(live, tiles("a", "d"));
  assert.equal(live.children[0], a);
  assert.equal(b.parentNode, null);
  assert.equal(live.children[1].textContent, "d");
  const [, d] = live.children;
  show(live, tiles("d", "e"));
  assert.equal(live.children[0], d);
  show(live, tiles("a", "d"));
  // The same key twice, or one that is another element now, makes no trouble.
  show(live, `${tiles("a", "a")}<b data-key="d">d</b>`);
  assert.equal(live.innerHTML, `${tiles("a", "a")}<b data-key="d">d</b>`);
});

test("an attribute changes only when the skin says something new", () => {
  const live = box(`<details class="a" lang="en"><summary>1</summary></details>`);
  const [details] = live.children;
  // Somebody opens it, and an older browser marks its container.
  details.setAttribute("open", "");
  details.setAttribute("data-cq", "q1");
  show(live, `<details class="b"><summary>2</summary></details>`);
  assert.equal(live.innerHTML, `<details class="b" open="" data-cq="q1"><summary>2</summary></details>`);
});

test("one large drawing as raw HTML is brought up to date inside, by its keys as well", () => {
  const player = (key, x, score) => `<g data-key="${key}" transform="translate(${x})"><text>${key}</text><text class="s">${score}</text></g>`;
  const wall = (...players) =>
    `<svg viewBox="0 0 90 50"><defs><linearGradient id="gold"><stop offset="0"/></linearGradient></defs>${players.join("")}<rect fill="url(#gold)"/></svg>`;
  const live = window.document.createElement("div");
  render(live, raw(wall(player("alex", 0, 501), player("sam", 40, 501))));
  const [svg] = live.children;
  const [, alex, sam, frame] = svg.children;
  // Sam moves to the front and scores; Alex goes home, and Kim comes.
  render(live, raw(wall(player("sam", 0, 441), player("kim", 40, 501))));
  assert.equal(live.innerHTML, wall(player("sam", 0, 441), player("kim", 40, 501)).replaceAll(/<(stop|rect)([^>]*)\/>/g, "<$1$2></$1>"));
  assert.deepEqual([live.children[0] === svg, svg.children[1] === sam, svg.children[3] === frame], [true, true, true]);
  assert.equal(alex.parentNode, null);
  assert.equal(svg.children[2].namespaceURI, "http://www.w3.org/2000/svg");
});

test("an element of a drawing that loses its shape gives way to another one", () => {
  const live = box(`<svg><circle cx="5" class="dart" fill="red"></circle><text x="1" textLength="9">9</text></svg>`);
  const inside = () => [...live.querySelectorAll("circle, text")];
  const [circle, text] = inside();
  // What a script of the skin moves by itself stays, and so does a shape that changes.
  circle.setAttribute("transform", "scale(2)");
  show(live, `<svg><circle cx="6"></circle><text x="2" textLength="9">9</text></svg>`);
  assert.deepEqual(inside(), [circle, text]);
  assert.equal(live.innerHTML, `<svg><circle cx="6" transform="scale(2)"></circle><text x="2" textLength="9">9</text></svg>`);
  // Without a cx, Safari would write about it to the console with every update.
  show(live, `<svg><circle></circle><text x="2">9</text></svg>`);
  assert.equal(live.innerHTML, `<svg><circle></circle><text x="2">9</text></svg>`);
  assert.ok(!inside().includes(circle) && !inside().includes(text));
});

test("a drawing keeps its namespaces, and a template what is in it", () => {
  const svg = (href, box) => `<svg viewBox="0 0 ${box} 1"><use xlink:href="#${href}"></use></svg><template><i>${href}</i></template>`;
  const live = box(svg("a", 1));
  const [drawing, template] = live.children;
  show(live, svg("b", 2));
  assert.equal(live.children[0], drawing);
  assert.equal(drawing.getAttribute("viewBox"), "0 0 2 1");
  assert.equal(drawing.firstElementChild.getAttribute("xlink:href"), "#b");
  assert.equal(live.children[1], template);
  assert.equal(template.innerHTML, "<i>b</i>");
  // Attributes that a script of the page added before are those that count at first.
  const own = window.document.createElement("div");
  own.innerHTML = `<p class="x" id="y"></p>`;
  const next = window.document.createElement("div");
  next.innerHTML = `<p class="x"></p>`;
  bringUpToDate(own, next);
  assert.equal(own.innerHTML, `<p class="x"></p>`);
});
