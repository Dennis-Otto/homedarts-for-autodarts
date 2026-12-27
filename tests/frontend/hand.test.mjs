// What somebody has a hand on is not drawn anew: a tap finds what it was for, and a field keeps
// what is typed in it.
import assert from "node:assert/strict";
import { test } from "node:test";

import { window } from "./dom.mjs";
import { Hand } from "../../custom_components/homedarts/frontend/hand.js";

const { document } = window;
const PAGE =
  `<button>+</button><input type="text"><input type="time"><input type="range"><input type="color"><input type="checkbox"><select><option>a</option></select><div class="more"></div>`;

// A root with something of each kind, and one inside of it that nobody told the hand of.
function page(t) {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const host = document.body.appendChild(document.createElement("div"));
  const root = host.attachShadow({ mode: "open" });
  root.innerHTML = PAGE;
  const inner = root.querySelector(".more").attachShadow({ mode: "open" });
  inner.innerHTML = `<textarea></textarea><button>ok</button>`;
  const hand = new Hand();
  hand.watch(root);
  const drawn = [];
  const draw = () => drawn.push("drawn");
  return {
    root,
    inner,
    hand,
    part: (selector) => root.querySelector(selector),
    does: (target, type, init = {}) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: type !== "change", ...init })),
    // Something comes that wants to be drawn: how often it has been by now, and how often after `time`.
    comes(time = 0) {
      drawn.length = 0;
      if (!hand.waits(draw)) draw();
      const now = drawn.length;
      t.mock.timers.tick(time);
      return [now, drawn.length];
    },
    passes: (time) => t.mock.timers.tick(time),
    drawn: () => drawn.length,
    end: () => host.remove(),
  };
}

test("what comes during a tap is drawn once after its click", (t) => {
  const { hand, part, does, comes, passes, drawn, end } = page(t);
  assert.deepEqual(comes(), [1, 1]);
  does(part("button"), "pointerdown");
  assert.deepEqual(comes(), [0, 0]);
  // The same thing twice is one.
  hand.waits(() => {});
  assert.deepEqual(comes(), [0, 0]);
  does(window, "pointerup");
  passes(30);
  assert.equal(drawn(), 0);
  does(part("button"), "click");
  // The click itself draws what it does, and right after it the rest comes.
  assert.deepEqual([hand.busy, drawn()], [false, 0]);
  passes(0);
  assert.equal(drawn(), 1);
  passes(10000);
  assert.equal(drawn(), 1);
  end();
});

test("a press without a click ends too", (t) => {
  const { part, does, comes, passes, drawn, end } = page(t);
  // The finger leaves the button before it lets go, or the browser takes it to scroll.
  for (const how of ["pointerup", "pointercancel"]) {
    does(part("button"), "pointerdown");
    assert.deepEqual(comes(1000), [0, 0]);
    does(window, how);
    passes(60);
    assert.equal(drawn(), 1, how);
  }
  // Nobody hears of the end, as where a message of the browser took the finger.
  does(part("button"), "pointerdown");
  assert.deepEqual(comes(4999), [0, 0]);
  passes(1);
  assert.equal(drawn(), 1);
  does(window, "pointerup");
  assert.deepEqual(comes(), [1, 1]);
  // What was pressed is gone all the same: there is nothing to wait for.
  const gone = part(".more").appendChild(document.createElement("button"));
  does(gone, "pointerdown");
  assert.deepEqual(comes(), [0, 0]);
  gone.remove();
  assert.deepEqual(comes(), [1, 1]);
  does(window, "pointerup");
  passes(60);
  // Another button of the mouse opens a menu, whose end nobody hears of.
  does(part("button"), "pointerdown", { button: 2 });
  assert.deepEqual(comes(), [1, 1]);
  end();
});

test("a slider stays under the finger as long as it moves", (t) => {
  const { part, does, comes, passes, drawn, end } = page(t);
  const slider = part("[type=range]");
  does(slider, "pointerdown");
  assert.deepEqual(comes(), [0, 0]);
  for (let step = 0; step < 4; step += 1) {
    passes(4000);
    does(slider, "input");
  }
  assert.equal(drawn(), 0);
  does(window, "pointerup");
  does(slider, "change");
  // What a browser tells late of the slider keeps nothing waiting.
  does(slider, "input");
  passes(60);
  assert.equal(drawn(), 1);
  // With the keys, nothing is held.
  does(slider, "input");
  does(slider, "change");
  assert.deepEqual(comes(), [1, 1]);
  end();
});

test("a field that somebody types in stays until they leave it or its text counts", (t) => {
  const { root, hand, part, does, comes, passes, drawn, end } = page(t);
  const field = part("[type=text]");
  field.focus();
  assert.deepEqual(comes(), [1, 1]);
  const types = () => does(field, "input");
  types();
  assert.deepEqual(comes(60000), [0, 0]);
  // A key in it, a tap in it for the cursor and a change elsewhere are no end.
  does(field, "keydown");
  does(field, "pointerdown");
  does(field, "click");
  does(part("[type=checkbox]"), "change");
  passes(60);
  assert.deepEqual([hand.busy, drawn()], [true, 0]);
  // Enter: the text counts, and the field keeps the keyboard.
  does(field, "change");
  assert.equal(drawn(), 0);
  passes(0);
  assert.deepEqual([drawn(), root.activeElement === field], [1, true]);
  // Tab goes on to the next field, before anything is drawn.
  types();
  assert.deepEqual(comes(), [0, 0]);
  does(field, "change");
  field.blur();
  part("[type=checkbox]").focus();
  assert.equal(drawn(), 0);
  passes(0);
  assert.equal(drawn(), 1);
  // A tap elsewhere does too, however short it is.
  field.focus();
  types();
  assert.deepEqual(comes(), [0, 0]);
  does(part("button"), "pointerdown");
  does(field, "change");
  field.blur();
  passes(0);
  assert.equal(drawn(), 0);
  does(window, "pointerup");
  does(part("button"), "click");
  passes(0);
  assert.equal(drawn(), 1);
  // Whoever goes elsewhere with Escape waits for nothing, and nor does a field that is gone.
  field.focus();
  types();
  hand.ends();
  assert.deepEqual([hand.busy, root.activeElement], [false, null]);
  field.focus();
  types();
  field.remove();
  assert.deepEqual(comes(), [1, 1]);
  end();
});

test("a time stays from its hours to its minutes", (t) => {
  const { part, does, comes, passes, drawn, end } = page(t);
  const time = part("[type=time]");
  time.focus();
  does(time, "input");
  does(time, "change");
  assert.deepEqual(comes(1000), [0, 0]);
  does(time, "input");
  does(time, "change");
  assert.deepEqual(comes(1000), [0, 0]);
  part("[type=text]").focus();
  passes(0);
  assert.equal(drawn(), 1);
  end();
});

test("a list or a palette of the browser stays open until something is chosen or left", (t) => {
  const { part, does, comes, passes, drawn, end } = page(t);
  for (const selector of ["select", "[type=color]"]) {
    const field = part(selector);
    field.focus();
    does(field, "pointerdown");
    assert.deepEqual(comes(60000), [0, 0], selector);
    does(field, "change");
    passes(0);
    assert.equal(drawn(), 1);
    does(field, "pointerdown");
    assert.deepEqual(comes(), [0, 0]);
    does(window, "pointerup");
    passes(60);
    assert.equal(drawn(), 0);
    field.blur();
    does(field, "focusout");
    passes(0);
    assert.equal(drawn(), 1);
    // A finger that begins to scroll there opens nothing.
    does(field, "pointerdown");
    assert.deepEqual(comes(), [0, 0]);
    does(window, "pointercancel");
    passes(60);
    assert.equal(drawn(), 1);
  }
  end();
});

test("a field of an element inside is left with a key or a tap that goes elsewhere", (t) => {
  const { inner, does, comes, passes, drawn, end } = page(t);
  const [field, button] = [inner.querySelector("textarea"), inner.querySelector("button")];
  // Nothing of the change reaches the page, and neither does the focus that stays inside.
  for (const goes of ["keydown", "click"]) {
    field.focus();
    does(field, "input");
    does(field, "keydown");
    assert.deepEqual(comes(1000), [0, 0], goes);
    does(field, goes);
    button.focus();
    if (goes === "click") does(button, "click");
    passes(0);
    assert.equal(drawn(), 1, goes);
  }
  end();
});
