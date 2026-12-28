// The speakers of the caller in the settings: which of them, what comes from there, and the test
// that measures how late one is. The board keeps all of it, so the form gets no value.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, settle, window } from "./dom.mjs";

const { document } = window;
const { delayOf, SPEAKER_FIELD_ELEMENT } = await loadCards();

const GAME = { platform: "homedarts", translation_key: "practice_game" };
const HOMEPOD = { entity_id: "media_player.homepod", name: "HomePod <b>", platform: "apple_tv", here: true, announces: false, louder: true, expected: 2500 };
const SONOS = { entity_id: "media_player.sonos", name: "Sonos", platform: "sonos", here: true, announces: true, louder: true, expected: 700 };
const ESP = { entity_id: "media_player.esp", name: "Kitchen <i>", platform: "esphome", here: true, announces: true, louder: false, expected: 600 };
const SETTINGS = { speakers: [], everything: true, volume: null, engine: null, quiet: null, screens: false, muted: false, delays: {} };
const PIPER = { engine: "tts.piper", name: "Piper", at_home: true, costs: false, limit: null };
const CLOUD = { engine: "tts.cloud", name: "Cloud", at_home: false, costs: true, limit: 1500 };
const BEEPS = [0, 1000, 2000, 3000];

async function picker(t, { boards = [DEVICE], context, admin = true, settings = {}, players = [HOMEPOD, SONOS], engines = [PIPER, CLOUD], twice = [], names = () => null, refuse = null, beeps = { played: true, beeps: BEEPS } } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout", "Date"], now: 9_000_000 });
  const asked = [];
  let kept = { ...SETTINGS, ...settings };
  const hass = {
    ...makeHass(),
    user: { is_admin: admin },
    entities: Object.fromEntries(boards.map((id, index) => [`select.${index}`, { ...GAME, entity_id: `select.${index}`, device_id: id }])),
    devices: { one: { name: "Cellar" }, two: { name: "Board", name_by_user: "Children <b>" } },
    callWS: async (message) => {
      asked.push(message);
      if (refuse) throw refuse;
      if (message.type === "homedarts/speaker_test") {
        if (beeps instanceof Error) throw beeps;
        return beeps;
      }
      if (message.type === "homedarts/set_speaker") {
        const { type: _, device_id: __, language: ___, pack: ____, delays = {}, ...change } = message;
        const all = Object.entries({ ...kept.delays, ...delays }).filter(([, delay]) => delay !== null);
        kept = { ...kept, ...change, delays: Object.fromEntries(all) };
      }
      return { settings: kept, players, engines: [...engines], twice, names: await names(message, kept) };
    },
  };
  const element = document.createElement(SPEAKER_FIELD_ELEMENT);
  if (context) element.context = context;
  element.hass = hass;
  document.body.append(element);
  await settle();
  const changes = async (name, value, checked = true) => {
    const field = $$(element, `[name="${name}"]`).find((one) => one.type !== "radio" && one.type !== "checkbox" ? true : one.value === value);
    if (["radio", "checkbox"].includes(field.type)) field.checked = checked;
    else field.value = value;
    field.dispatchEvent(new window.Event("change", { bubbles: true }));
    await settle();
    const { type, device_id: _, language: __, pack: ___, ...change } = asked.at(-1);
    return type === "homedarts/set_speaker" ? change : type;
  };
  const press = async (name) => {
    $$(element, "button").find((one) => one.getAttribute("aria-label") === name).click();
    await settle();
  };
  const taps = async (...waits) => {
    for (const wait of waits) {
      t.mock.timers.tick(wait);
      const spot = $(element, ".taps");
      spot.dispatchEvent(new window.Event("pointerdown", { bubbles: true }));
      spot.dispatchEvent(new window.Event("click", { bubbles: true }));
      await settle();
      t.mock.timers.tick(0);
    }
  };
  const says = (selector = "fieldset") => $$(element, selector).map((one) => one.textContent.replace(/\s+/g, " ").trim());
  return { element, asked, hass, changes, press, taps, says };
}
test.afterEach(() => document.body.replaceChildren());

test("without a speaker chosen there are only the list and the quiet hours, and nothing changes", async (t) => {
  const { element, asked, says } = await picker(t);
  assert.deepEqual(asked, [{ type: "homedarts/speaker_settings", language: "en", device_id: DEVICE }]);
  assert.deepEqual(says(".voice span"), ["HomePod <b>Is heard after about 2.5 s", "SonosIs heard after about 0.7 s"]);
  assert.deepEqual(says(".part"), ["Quiet hours The screens are softer at night, and nothing flashes".replace("hours ", "hours")]);
  // A tap beside the buttons does nothing.
  $(element, "legend").click();
  assert.equal(asked.length, 1);
});

test("each choice goes to the board at once", async (t) => {
  const { element, changes } = await picker(t, { context: { device: DEVICE, pack: "home" } });
  assert.deepEqual(await changes("speaker", SONOS.entity_id), { speakers: [SONOS.entity_id] });
  assert.deepEqual(await changes("speaker", HOMEPOD.entity_id), { speakers: [SONOS.entity_id, HOMEPOD.entity_id] });
  assert.deepEqual(await changes("speaker", SONOS.entity_id, false), { speakers: [HOMEPOD.entity_id] });
  assert.deepEqual(await changes("everything", "no"), { everything: false });
  assert.deepEqual(await changes("everything", "yes"), { everything: true });
  assert.deepEqual(await changes("volume", "40"), { volume: 40 });
  assert.deepEqual(await changes("volume", ""), { volume: null });
  assert.deepEqual(await changes("engine", "tts.cloud"), { engine: "tts.cloud" });
  assert.deepEqual(await changes("engine", ""), { engine: null });
  assert.equal($(element, '[name="screens"]'), null);
  assert.deepEqual(await changes("quiet", "on"), { quiet: ["22:00", "08:00"], screens: true });
  assert.equal($(element, '[name="screens"]').checked, true);
  assert.deepEqual(await changes("from", "21:30"), { quiet: ["21:30", "08:00"] });
  assert.deepEqual(await changes("to", "07:00"), { quiet: ["21:30", "07:00"] });
  // Somebody types a new time, and the field is empty for a moment.
  const last = await changes("to", "");
  assert.deepEqual(last, { quiet: ["21:30", "07:00"] });
  // The speakers alone are silent then.
  assert.deepEqual(await changes("screens", "on", false), { screens: false });
  assert.notEqual($(element, '[name="from"]'), null);
  assert.deepEqual(await changes("quiet", "on", false), { quiet: null });
  assert.equal($(element, '[name="from"]'), null);
});

test("a board without speakers has quiet hours for its screens", async (t) => {
  const { element, changes } = await picker(t);
  assert.deepEqual(await changes("screens", "on"), { quiet: ["22:00", "08:00"], screens: true });
  assert.deepEqual(await changes("from", "21:30"), { quiet: ["21:30", "08:00"] });
  assert.deepEqual(await changes("screens", "on", false), { screens: false });
  assert.equal($(element, '[name="from"]'), null);
  // The hours of before come back.
  assert.deepEqual(await changes("screens", "on"), { screens: true });
  assert.equal($(element, '[name="from"]').value, "21:30");
});

test("an answer waits for the next tap, and for a time that somebody types", async (t) => {
  const { element, asked, changes } = await picker(t, { settings: { speakers: [SONOS.entity_id], quiet: ["22:00", "08:00"] } });
  const presses = (target, ...types) => types.forEach((type) => target.dispatchEvent(new window.PointerEvent(type, { bubbles: true, composed: true })));
  const [, second] = $$(element, '[name="speaker"]');
  $(element, '[name="everything"][value="no"]').click();
  presses(second, "pointerdown");
  await settle();
  assert.equal(second.isConnected, true);
  presses(second, "pointerup");
  second.click();
  t.mock.timers.tick(0);
  await settle();
  assert.deepEqual([asked.at(-1).speakers, second.isConnected], [[], false]);
  await changes("speaker", SONOS.entity_id);
  // The hours count at once, and the minutes find the same field.
  const from = $(element, '[name="from"]');
  from.focus();
  presses(from, "input");
  assert.deepEqual(await changes("from", "07:00"), { quiet: ["07:00", "08:00"] });
  presses(from, "input");
  assert.deepEqual(await changes("from", "07:30"), { quiet: ["07:30", "08:00"] });
  assert.equal(from.isConnected, true);
  from.blur();
  t.mock.timers.tick(0);
  assert.deepEqual([from.isConnected, $(element, '[name="from"]').value], [false, "07:30"]);
});

test("the list says what comes from there, by the slowest speaker", async (t) => {
  const chosen = async (speakers, more = {}) => {
    const { element, says } = await picker(t, { settings: { speakers, ...more } });
    const words = says()[0];
    element.remove();
    t.mock.timers.reset();
    return ["Fast enough for everything", "Single darts would come too late", "Too slow to keep up"].filter((one) => words.includes(one));
  };
  assert.deepEqual(await chosen([SONOS.entity_id]), ["Fast enough for everything"]);
  assert.deepEqual(await chosen([SONOS.entity_id, HOMEPOD.entity_id]), ["Single darts would come too late"]);
  assert.deepEqual(await chosen([SONOS.entity_id], { delays: { [SONOS.entity_id]: 4000 } }), ["Too slow to keep up"]);
});

test("the settings say when the voice knows no names, and who could say them", async (t) => {
  const NAMELESS = "This voice says no names, so what comes from the speakers leaves them out. Choose a voice for them here, or one under “Voice” that learns the names of your players.";
  // Home Assistant answers for a voice as it is asked, and the slow one is over by the time it does.
  let slow;
  const names = ({ pack = null }, { engine }) => (pack === "slow" ? new Promise((done) => (slow = done)) : pack && (pack === "mine" || engine !== null));
  const { element, asked, says, changes } = await picker(t, { context: { device: DEVICE, pack: "bought" }, settings: { speakers: [SONOS.entity_id] }, names });
  assert.deepEqual([asked[0].pack, says(".box"), says(".error")], ["bought", [NAMELESS], []]);
  await changes("engine", "tts.piper");
  assert.deepEqual([asked.at(-1).pack, says(".box")], ["bought", []]);
  await changes("engine", "");
  assert.deepEqual(says(".box"), [NAMELESS]);
  // Another voice is another question, but the list stays there meanwhile.
  element.context = { device: DEVICE, pack: "slow" };
  await settle();
  assert.deepEqual([asked.at(-1).pack, says(".voice").length], ["slow", 2]);
  element.context = { device: DEVICE, pack: "mine" };
  await settle();
  slow(false);
  await settle();
  assert.deepEqual([asked.at(-1).pack, says(".box")], ["mine", []]);
  // The form tells the same again with every change of something else.
  const count = asked.length;
  element.context = { device: DEVICE, pack: "mine" };
  await settle();
  assert.equal(asked.length, count);
  // The browser's voice says why nothing at all comes from there.
  element.context = { device: DEVICE, pack: "browser" };
  await settle();
  assert.deepEqual([asked.at(-1).pack, says(".box"), says(".error").length], [undefined, [], 1]);
});

test("the settings warn of what nobody would hear, or would hear twice", async (t) => {
  const { says, element } = await picker(t, {
    settings: { speakers: [SONOS.entity_id], engine: null, volume: 45, quiet: ["22:00", "07:00"] },
    twice: ["The caller", "Practice <i>"],
  });
  assert.deepEqual(says(".error"), [
    "These automations speak there, too: The caller, Practice <i>. Switch them off, or you hear everything twice.",
    "The browser's voice can't come from a speaker. Record or choose one under “Voice”, or choose one here.",
  ]);
  assert.equal($(element, '[name="volume"] option[selected]').value, "45");
  assert.deepEqual(says('[name="engine"] option'), ["None, only the recorded voice", "Piper", "Cloud (may cost money)"]);
});

test("a speaker that takes no volume for a call is offered none", async (t) => {
  const volume = async (speakers, players = [HOMEPOD, SONOS, ESP]) => {
    const { element, says } = await picker(t, { settings: { speakers }, players });
    const found = [Boolean($(element, '[name="volume"]')), says('[aria-label="How loud"] p')];
    element.remove();
    t.mock.timers.reset();
    return found;
  };
  assert.deepEqual(await volume([HOMEPOD.entity_id]), [true, []]);
  assert.deepEqual(await volume([ESP.entity_id]), [false, ["Always as loud as they are set themselves: Kitchen <i>"]]);
  assert.deepEqual(await volume([ESP.entity_id, SONOS.entity_id]), [true, ["Always as loud as they are set themselves: Kitchen <i>"]]);
  // Nobody knows of one that is away.
  assert.deepEqual(await volume([ESP.entity_id], [{ ...ESP, here: false }]), [true, []]);
});

test("a voice that costs says how much of it there is in a month", async (t) => {
  const { changes, says } = await picker(t, { settings: { speakers: [SONOS.entity_id] }, context: { device: DEVICE, pack: "home" } });
  const words = () => says('[aria-label^="Voice for"] p');
  assert.deepEqual(words(), []);
  await changes("engine", "tts.cloud");
  assert.deepEqual(words(), ["Each word counts towards the monthly limit of this provider: 1,500 characters."]);
  await changes("engine", "tts.piper");
  assert.deepEqual(words(), []);
});

test("a voice that ElevenLabs switches off says so in time, and who chooses another one", async (t) => {
  const eleven = { engine: "tts.elevenlabs", name: "ElevenLabs", at_home: false, costs: true, limit: null };
  const leaves = { state: "leaving", voice: "Roger <b>", successor: "Darian - Warm Grounded Storyteller", until: "2026-12-31" };
  const engines = [PIPER, { ...eleven, ends: leaves }];
  const { element, asked, changes, says } = await picker(t, { settings: { speakers: [SONOS.entity_id] }, engines });
  const words = () => says("[role=note] p");
  const where = "It is chosen in the options of ElevenLabs in Home Assistant. HomeDarts changes nothing there.";
  assert.deepEqual(words(), []);
  await changes("engine", eleven.engine);
  assert.deepEqual(words(), [
    "What has no recording, such as a new name, comes in the voice Roger <b> here. ElevenLabs switches that one off on December 31, 2026, and then it may be missing or come in another voice. Choose another one before that.",
    "ElevenLabs suggests Darian - Warm Grounded Storyteller in its place, from its library, which needs a paid plan. With a free account, create a voice of your own there.",
    where,
  ]);
  const link = $(element, "[role=note] a");
  assert.deepEqual([link.textContent, link.getAttribute("href")], ["Open these options", "/config/integrations/integration/elevenlabs"]);
  // Whoever comes back from there sees what is so now. A page that goes asks for nothing.
  const comes = async (hidden, ends) => {
    const count = asked.length;
    engines[1] = { ...eleven, ends };
    t.mock.getter(document, "hidden", () => hidden);
    document.dispatchEvent(new window.Event("visibilitychange"));
    await settle();
    return asked.slice(count).map(({ type }) => type);
  };
  assert.deepEqual(await comes(true, null), []);
  assert.deepEqual(await comes(false, { ...leaves, state: "over", successor: null }), ["homedarts/speaker_settings"]);
  assert.deepEqual(words(), [
    "What has no recording, such as a new name, comes in the voice Roger <b> here. ElevenLabs had announced that it would switch that one off on December 31, 2026. HomeDarts still asks for it, but it may be missing or come in another voice. Choose another one.",
    where,
  ]);
  await comes(false, { state: "refused", voice: "x9", successor: null, until: null });
  assert.deepEqual(words(), ["What has no recording, such as a new name, is missing: ElevenLabs refuses x9, the voice for it. Choose another one.", where]);
  await comes(false, null);
  assert.deepEqual(words(), []);
  // Then there is nothing to wait for, and nobody asks for a page that is gone.
  assert.deepEqual(await comes(false, leaves), []);
  await changes("volume", "40");
  assert.equal(words().length, 3);
  element.remove();
  assert.deepEqual(await comes(false, leaves), []);
});

test("an engine and a speaker that are gone stay where somebody can see it", async (t) => {
  const away = { ...HOMEPOD, here: false };
  const { element, says } = await picker(t, { settings: { speakers: [away.entity_id], engine: "tts.gone" }, players: [away] });
  assert.equal($(element, '[name="engine"] option[selected]').value, "tts.gone");
  assert.deepEqual([says(".voice span"), $(element, "[data-test]")], [["HomePod <b>Not available right now"], null]);
  assert.deepEqual(says(".error"), []);
});

test("taps along with the beeps tell how late a speaker is", async (t) => {
  const { element, asked, press, taps, says } = await picker(t);
  await press("Test HomePod <b>");
  assert.deepEqual(asked.at(-1), { type: "homedarts/speaker_test", device_id: DEVICE, entity_id: HOMEPOD.entity_id });
  assert.equal(element.shadowRoot.activeElement.className, "beat main");
  // The first beep comes as a surprise.
  await taps(1900, 890);
  assert.equal($(element, ".taps").textContent, "●●○○");
  await taps(1010, 1000);
  assert.deepEqual(asked.at(-1).delays, { [HOMEPOD.entity_id]: 1800 });
  assert.deepEqual(says("[role=status]"), ["HomePod <b> is heard after 1.8 s, and the caller goes by that now."]);
  assert.equal(says(".voice span")[0], "HomePod <b>Is heard after 1.8 s, as measured");
  await press("Forget what was measured for HomePod <b>");
  assert.deepEqual(asked.at(-1).delays, { [HOMEPOD.entity_id]: null });
  assert.equal(says(".voice span")[0], "HomePod <b>Is heard after about 2.5 s");
});

test("the keyboard taps as well, once for each time a key comes down", async (t) => {
  const { element, press, asked } = await picker(t);
  await press("Test Sonos");
  const key = (name, more = {}) => $(element, ".beat").dispatchEvent(new window.KeyboardEvent("keydown", { key: name, bubbles: true, ...more }));
  t.mock.timers.tick(700);
  key("Tab");
  key(" ");
  key(" ", { repeat: true });
  assert.equal($(element, ".taps").textContent, "●○○○");
  for (const name of ["Enter", " ", " "]) {
    t.mock.timers.tick(1000);
    key(name);
  }
  await settle();
  assert.deepEqual(asked.at(-1).delays, { [SONOS.entity_id]: 700 });
  $(element, '[name="speaker"]').dispatchEvent(new window.KeyboardEvent("keydown", { key: " ", bubbles: true }));
});

test("taps that don't fit the beeps measure nothing", async (t) => {
  const { press, taps, says, asked } = await picker(t);
  await press("Test Sonos");
  await taps(700, 200, 200, 200);
  assert.deepEqual(says("[role=status]"), ["The taps didn't fit the beeps. Try it once more."]);
  // Nobody taps at all.
  await press("Test Sonos");
  t.mock.timers.tick(16_000);
  assert.deepEqual(says("[role=status]"), ["The taps didn't fit the beeps. Try it once more."]);
  assert.equal(asked.some(({ type }) => type === "homedarts/set_speaker"), false);
});

test("the delay is the middle of the taps, and never less than none", () => {
  assert.equal(delayOf([1400, 2620, 3580, 4600], BEEPS), 1600);
  assert.equal(delayOf([-40, 960, 1950, 2970], BEEPS), 0);
  assert.equal(delayOf([12_000, 13_000, 14_000, 15_000], BEEPS), 10_000);
  // One beep missed: the first tap is a second late.
  assert.equal(delayOf([2600, 2700, 3600, 4600], BEEPS), null);
});

test("a speaker that plays nothing is named", async (t) => {
  for (const beeps of [{ played: false, why: "off" }, new Error("away")]) {
    const { element, press, says } = await picker(t, { beeps });
    await press("Test Sonos");
    assert.deepEqual(says("[role=status]"), ["Sonos didn't play the beeps."]);
    element.remove();
    t.mock.timers.reset();
  }
});

test("a tap before the beeps are on their way, and the end of the settings, count for nothing", async (t) => {
  let answer;
  const { element, hass, press, taps } = await picker(t);
  const ask = hass.callWS;
  hass.callWS = (message) => (message.type === "homedarts/speaker_test" ? new Promise((resolve) => (answer = resolve)) : ask(message));
  await press("Test Sonos");
  await taps(100);
  assert.equal($(element, ".taps").textContent, "○○○○");
  element.remove();
  answer({ played: true, beeps: BEEPS });
  await settle();
  assert.equal(element._beat, null);
});

test("with several boards somebody chooses one, unless the card has its own", async (t) => {
  const { element, asked, changes } = await picker(t, { boards: ["one", "two", "three"] });
  assert.deepEqual($$(element, '[name="board"] option').map((one) => one.textContent), ["Cellar", "Children <b>", "three"]);
  $(element, '[name="board"]').focus();
  assert.equal(await changes("board", "two"), "homedarts/speaker_settings");
  assert.equal(asked.at(-1).device_id, "two");
  assert.equal(element.shadowRoot.activeElement.name, "board");
  element.context = { device: "three" };
  assert.equal($(element, '[name="board"]'), null);
});

test("without a board there is nothing to choose", async (t) => {
  const { asked, says } = await picker(t, { boards: [] });
  assert.deepEqual([asked, says()], [[], ["SpeakersSet up a board first, and choose its speakers here afterwards."]]);
});

test("whoever is no administrator sees the choice and changes nothing", async (t) => {
  const { element, says } = await picker(t, { admin: false, players: [] });
  assert.equal($(element, "fieldset").disabled, true);
  assert.match(says()[0], /Only an administrator can change the speakers\.Home Assistant has no speaker yet/);
});

test("an error of Home Assistant stands below, in its own words", async (t) => {
  const { says, element, asked } = await picker(t, { refuse: { message: "No such <board>" } });
  assert.deepEqual(says(".error"), ["No such <board>"]);
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.equal(asked.length, 1);
  element.remove();
  t.mock.timers.reset();
  assert.deepEqual((await picker(t, { refuse: {} })).says(".error"), []);
});
