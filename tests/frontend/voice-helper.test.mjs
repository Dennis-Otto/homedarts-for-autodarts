// The names that a chosen voice lacks on the speakers, and the tap that lets an engine say them.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import { $, $$ } from "./dom.mjs";
import { freshVoice, picker } from "./voice-picker.mjs";

const BRAY = { pack: "russ-bray", sounds: 600, recorded: false, missing: 0, own: 0 };
const PIPER = { engine: "tts.piper", name: "Piper", at_home: true, costs: false, limit: null, ends: null };
const GOOGLE = { engine: "tts.google", name: "Google", at_home: false, costs: false, limit: null, ends: null };
const ELEVEN = { engine: "tts.eleven", name: "ElevenLabs", at_home: false, costs: true, limit: 10000, ends: null };
const told = (more = {}) => ({ settings: { speakers: ["media_player.bar"], engine: null }, players: [], engines: [PIPER, GOOGLE, ELEVEN], names: false, ...more });

beforeEach(freshVoice);

// The page of the voices with a chosen one, in a home with a board and a speaker.
async function page({ answer = told(), set = () => told({ names: true }), player = true, data = BRAY.pack, packs = [BRAY], context = { device: "board 2" }, ...more } = {}) {
  const shown = await picker({
    ...more,
    packs,
    more: { "homedarts/speaker_settings": () => (typeof answer === "function" ? answer() : answer), "homedarts/set_speaker": set },
  });
  const { element, hass } = shown;
  if (player) hass.states = { ...hass.states, "media_player.bar": { state: "idle", attributes: {} } };
  hass.entities = { ...hass.entities, "sensor.board": { entity_id: "sensor.board", platform: "homedarts", device_id: "board 1" } };
  element.context = context;
  element.data = data;
  await shown.press("Listen");
  const box = () => $$(element, ".box").map((one) => [...one.querySelectorAll("p, button")].map(({ textContent }) => textContent.trim()));
  const asked = () => shown.asked.filter(({ type }) => type.includes("speaker"));
  return { ...shown, box, asked };
}

const LACKS = "No names come from the speakers, as this voice has none: not who throws first, who leads or who has won.";
const GO = "On the internet: the names of your players go to the provider.";

test("below a voice without names stands the engine at home that can say them, and one tap chooses it", async () => {
  const { box, asked, press, element } = await page({ answer: told({ engines: [PIPER, ELEVEN] }) });
  assert.deepEqual(box(), [[LACKS, "Say the names with Piper"]]);
  assert.deepEqual(asked(), [{ type: "homedarts/speaker_settings", device_id: "board 2", language: "en", pack: "russ-bray" }]);
  await press("Say the names with Piper");
  assert.deepEqual(asked()[1], { type: "homedarts/set_speaker", engine: "tts.piper", device_id: "board 2", language: "en", pack: "russ-bray" });
  assert.deepEqual(box(), [["From now on, Piper says the names on the speakers."]]);
  assert.equal($(element, ".box").getAttribute("role"), "status");
  element.remove();
});

test("one on the internet says where the names go, and one that costs what counts and how much it may be", async () => {
  const free = await page({ answer: told({ engines: [PIPER, GOOGLE] }) });
  assert.deepEqual(free.box(), [[LACKS, "Say the names with Piper", GO, "Say the names with Google"]]);
  free.element.remove();
  const paid = await page({ answer: told({ engines: [ELEVEN] }) });
  assert.deepEqual(paid.box(), [
    [LACKS, GO, "Each word counts towards the monthly limit of this provider: 10,000 characters.", "Say the names with ElevenLabs (may cost money)"],
  ]);
  // Nothing is chosen before that tap.
  assert.equal(paid.asked().length, 1);
  paid.element.remove();
});

test("a voice that can learn the names leads to its own button", async () => {
  const adds = { names: 2, characters: null, sure: true, at_home: true };
  const { box, element } = await page({ packs: [{ ...BRAY, origin: { goes_on: true, adds } }], answer: told({ engines: [] }) });
  assert.deepEqual(box(), [[LACKS, "It can learn them: tap “Add the names of your players”."]]);
  element.remove();
});

test("nobody reads of it where the names come, or where nobody can change it", async () => {
  const none = [
    { answer: told({ names: true }) },
    { answer: told({ names: null }) },
    { answer: told({ engines: [] }) },
    { answer: told({ settings: { speakers: [], engine: null } }) },
    {
      answer: () => {
        throw new Error("An older Home Assistant");
      },
    },
  ];
  for (const one of none) {
    const { box, asked, element } = await page(one);
    assert.deepEqual([box(), asked().length, $$(element, ".error").length], [[], 1, 0]);
    element.remove();
  }
  for (const one of [{ admin: false }, { player: false }, { data: "gone" }, { data: null }]) {
    const { box, asked, element } = await page(one);
    assert.deepEqual([box(), asked()], [[], []]);
    element.remove();
  }
});

test("another voice asks anew, and an answer for the one before it changes nothing", async () => {
  const waits = [];
  const packs = [BRAY, { ...BRAY, pack: "cori" }];
  const { box, asked, element, press } = await page({ packs, context: null, answer: () => new Promise((done) => waits.push(done)) });
  element.data = "cori";
  assert.deepEqual(asked().map(({ device_id: device, pack }) => [device, pack]), [["board 1", "russ-bray"], ["board 1", "cori"]]);
  waits[0](told());
  await press("Listen");
  assert.deepEqual(box(), []);
  waits[1](told());
  await press("Listen");
  assert.equal(box().length, 1);
  element.remove();
});

test("a choice that Home Assistant doesn't take says so, and the offer stays", async () => {
  const { box, press, element } = await page({
    set: () => {
      throw new Error("no");
    },
  });
  await press("Say the names with Piper");
  assert.equal(box().length, 1);
  assert.equal($(element, ".error").textContent, "That didn't work. Home Assistant doesn't answer.");
  element.remove();
});
