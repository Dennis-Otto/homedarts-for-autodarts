// The note in the settings: what somebody chose on the page "Sound & show" is stronger than they are.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, DEVICE, loadCards, makeHass, settle, text, update } from "./dom.mjs";

const { CHOSEN_FIELD_ELEMENT } = await loadCards();
const PRACTICE = "sensor.practice_remaining";
const told = (options) => ({ [PRACTICE]: { state: "unknown", attributes: options ? { household: { mood: null, options, everybody: false } } : {} } });

function note(options, context) {
  const asked = [];
  const hass = makeHass({ states: told(options), callWS: async (message) => asked.push(message) });
  const element = document.createElement(CHOSEN_FIELD_ELEMENT);
  if (context) element.context = context;
  element.hass = hass;
  document.body.append(element);
  return { asked, element, hass };
}

test("the settings say what is chosen elsewhere, and one tap takes it back", async () => {
  const { asked, element, hass } = note({ tricks: "off", skin: "pixel" });
  assert.equal(text(element, "p"), "Chosen on the scoreboard’s page “Sound & show” and stronger than what you set here: Party fun, Look.");
  $(element, "p").click();
  assert.deepEqual(asked, []);
  const button = $(element, "button");
  element.hass = { ...hass };
  assert.equal($(element, "button"), button);
  button.click();
  await settle();
  assert.deepEqual(asked, [{ type: "homedarts/set_household", device_id: DEVICE, options: { tricks: null, skin: null } }]);
  element.hass = update(hass, told({}));
  assert.deepEqual([element.shadowRoot.innerHTML, element.style.display], ["", "none"]);
});

test("the settings of a look are the look's", async () => {
  const { asked, element } = note({ skin_pixel: { led: "red" }, "skin_big-show": { crowd: false } });
  assert.match(text(element, "p"), /: Look\.$/);
  $(element, "button").click();
  await settle();
  assert.deepEqual(asked[0].options, { skin_pixel: null, "skin_big-show": null });
});

test("without a choice there is no note, and it goes by the board of the form", () => {
  assert.equal(note(null).element.shadowRoot.innerHTML, "");
  assert.equal(note({ skin: "pixel" }, { device: "another board" }).element.shadowRoot.innerHTML, "");
  assert.ok($(note({ skin: "pixel" }, { device: DEVICE }).element, "button"));
});
