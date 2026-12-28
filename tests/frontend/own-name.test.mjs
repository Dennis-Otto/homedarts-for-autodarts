// The name of a player that somebody has spoken themselves: what the players card says of it when the player
// goes or gets another name, and the microphone for the new one.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, settle, signed, window } from "./dom.mjs";
import { microphone, noMicrophone } from "./microphone.mjs";

const { callerAudio, OWN_NAME_ELEMENT } = await loadCards();

const WILL = { pack: "Will", people: ["alex"], mine: ["180", "alex"] };
const player = (name) => ({ name, legs_played: 3, legs_won: 1, matches_played: 1, matches_won: 0 });

// The dialog of the players card for what somebody does with Alex, and what it asks of Home Assistant.
function dialogOf(action, { packs = [WILL], away, language = "en", keeps = () => null } = {}) {
  const asked = [];
  const told = { packs: Promise.resolve(packs && { packs }) };
  const answers = { "homedarts/voice_packs": () => told.packs, "homedarts/voice_names": () => (away === null ? null : { away }), call_service: () => ({}), "homedarts/own_sound": keeps };
  const callWS = async (message) => {
    asked.push(message);
    return answers[message.type](message);
  };
  const states = { "sensor.player_profiles": { state: "2", attributes: { players: [player("Alex"), player("Lea")] } } };
  const hass = makeHass({ states, language, callWS, user: { name: "Admin", is_admin: true, is_owner: false } });
  const card = mount("homedarts-players-card", hass);
  const open = (what) => {
    $$(card, "[data-manage]")
      .find(({ dataset }) => dataset.manage === "Alex")
      .click();
    $(card, `.manage-menu [data-action=${what}]`).click();
  };
  open(action);
  const dialog = $(card, ".manage-dialog");
  const rename = async (name) => {
    dialog.querySelector("input").value = name;
    dialog.querySelector(".manage-form").dispatchEvent(new window.Event("submit", { cancelable: true }));
    await settle();
  };
  const own = () => dialog.querySelector(OWN_NAME_ELEMENT);
  const press = async (words) => {
    const button = $$(own(), "button").find((one) => signed(one) === words);
    button.focus();
    button.click();
    for (let turn = 0; turn < 12; turn += 1) await settle();
  };
  return { card, dialog, asked, told, open, rename, own, press };
}
const confirmOf = (dialog) => dialog.querySelector(".manage-confirm");
const staysOf = (dialog) => dialog.querySelector(".manage-own");

test("whoever deletes a player reads first that a spoken name stays, and how it goes for good", async () => {
  const { dialog } = dialogOf("delete", { packs: [WILL, { pack: "Amy", people: ["lea"] }, { pack: "Bo", people: ["ALEX"] }] });
  // Nobody confirms before the answer is there.
  assert.equal(confirmOf(dialog).disabled, true);
  assert.equal(staysOf(dialog).hidden, true);
  await settle();
  assert.equal(confirmOf(dialog).disabled, false);
  assert.equal(staysOf(dialog).hidden, false);
  assert.equal(
    staysOf(dialog).textContent,
    "Somebody has spoken the name Alex themselves (voice: Will, Bo). That recording isn't deleted with the player: " +
      "Home Assistant puts it aside until somebody of this name plays again. To delete it for good, remove it first, " +
      'in the settings of the caller under "Say it yourself" of that voice.',
  );
});

test("whoever makes one player of two reads the same, also as they type the name of the other one", async () => {
  const merge = dialogOf("merge");
  assert.equal(confirmOf(merge.dialog).disabled, true);
  await settle();
  assert.equal(confirmOf(merge.dialog).disabled, false);
  assert.match(staysOf(merge.dialog).textContent, /^Somebody has spoken the name Alex themselves \(voice: Will\)/);
  const { dialog } = dialogOf("rename");
  const type = (value) => {
    dialog.querySelector("input").value = value;
    dialog.querySelector("input").dispatchEvent(new window.Event("input", { bubbles: true }));
  };
  // A new name can be there before the answer is.
  type("lea");
  assert.deepEqual([confirmOf(dialog).disabled, staysOf(dialog).hidden], [false, true]);
  await settle();
  assert.match(staysOf(dialog).textContent, /^Somebody has spoken the name Alex themselves/);
  assert.equal(staysOf(dialog).hidden, false);
  // A name of nobody takes the recording along.
  type("Kim");
  assert.deepEqual([staysOf(dialog).hidden, staysOf(dialog).textContent], [true, ""]);
});

test("without a spoken name, the dialog says nothing of one", async () => {
  // A call of somebody's own, a Home Assistant of before the update, and one that tells of no voices.
  for (const packs of [[], [{ pack: "Will", people: [], mine: ["alex"] }], [{ pack: "Will" }], null]) {
    const { dialog } = dialogOf("delete", { packs });
    await settle();
    assert.deepEqual([staysOf(dialog).hidden, staysOf(dialog).textContent, confirmOf(dialog).disabled], [true, "", false]);
  }
});

test("whoever deletes, merges or renames a player reads which boards aren't loaded, as a birthday stays there", async () => {
  for (const action of ["delete", "merge", "rename"]) {
    const { dialog } = dialogOf(action, { away: ["Cellar", "Loft"] });
    const away = dialog.querySelector(".manage-away");
    assert.equal(away.hidden, true);
    await settle();
    const says = "Not loaded right now: Cellar, Loft. If Alex has a birthday there as well, it stays there and comes back with the board.";
    assert.deepEqual([away.hidden, away.textContent, confirmOf(dialog).disabled], [false, says, false], action);
  }
  // Every board is there, and a Home Assistant of before the update says nothing of it.
  for (const away of [[], undefined, null]) {
    const { dialog } = dialogOf("delete", { away });
    await settle();
    assert.deepEqual([dialog.querySelector(".manage-away").hidden, confirmOf(dialog).disabled], [true, false]);
  }
});

test("an answer about the voices counts only for the dialog that asked", async () => {
  const { dialog, told, open } = dialogOf("merge");
  dialog.close();
  let answer;
  told.packs = new Promise((resolve) => (answer = resolve));
  open("delete");
  dialog.close();
  told.packs = Promise.resolve({ packs: [] });
  open("delete");
  await settle();
  answer({ packs: [WILL] });
  await settle();
  assert.equal(staysOf(dialog).hidden, true);
});

test("after a rename, the card says that the caller goes on saying the old name, and takes the new one", async () => {
  const mic = microphone();
  const { card, dialog, asked, rename, own, press, open } = dialogOf("rename", { packs: [WILL, { ...WILL, pack: "Bo" }] });
  await rename("Kim");
  assert.equal(dialog.open, true);
  assert.equal(dialog.querySelector("h2").textContent, "Alex is called Kim now");
  const says = "For Kim, the caller goes on saying what somebody has spoken for Alex (voice: Will, Bo). If that doesn't fit any more, speak the new name.";
  assert.equal($(own(), "p").textContent, says);
  const close = dialog.querySelector(".manage-cancel");
  assert.deepEqual([confirmOf(dialog).hidden, close.textContent, card.shadowRoot.activeElement === close], [true, "Close", true]);
  // Another call, or a list to choose from, isn't what this is about.
  assert.equal($(own(), "select"), null);
  await press("● Speak Kim");
  assert.equal(own().shadowRoot.activeElement.textContent, "■ Done");
  await press("■ Done");
  assert.equal(mic.stopped, 1);
  window.AudioContext = undefined;
  callerAudio.context = null;
  await press("play Listen");
  await press("Keep");
  const sent = asked.filter(({ type }) => type === "homedarts/own_sound");
  assert.deepEqual(
    sent.map(({ pack, name, more, language, audio }) => [pack, name, more, language, atob(audio).slice(0, 4)]),
    [
      ["Will", "Kim", false, "en", "RIFF"],
      ["Bo", "Kim", false, "en", "RIFF"],
    ],
  );
  // The caller doesn't say the old one any more, also while somebody speaks it once more.
  const lines = () => $$(own(), "p").map(({ textContent }) => textContent);
  const quiet = "Ask the others for five seconds of quiet first: voices and music in the background stay in the recording otherwise.";
  assert.deepEqual(lines(), [quiet, "Kept. From now on, that is your call.", ""]);
  await press("● Speak Kim");
  assert.deepEqual(lines(), [quiet, "Speak now, ten seconds at most.", ""]);
  await press("■ Done");
  // A tap beside the buttons is none.
  $(own(), ".mic").click();
  close.click();
  assert.equal(own(), null);
  open("rename");
  assert.deepEqual([confirmOf(dialog).hidden, close.textContent], [false, "Cancel"]);
  noMicrophone();
});

test("whoever closes the dialog in the middle leaves no microphone open", async () => {
  const mic = microphone();
  const { dialog, rename, press } = dialogOf("rename");
  await rename("Kim");
  await press("● Speak Kim");
  dialog.close();
  assert.equal(mic.stopped, 0);
  for (let turn = 0; turn < 12; turn += 1) await settle();
  assert.equal(mic.stopped, 1);
  noMicrophone();
});

test("what Home Assistant refuses stays to be tried again, with the reason", async () => {
  microphone();
  const reasons = [new Error("Full"), null];
  const { rename, own, press } = dialogOf("rename", { keeps: () => Promise.reject(reasons.shift()) });
  await rename("Kim");
  await press("● Speak Kim");
  await press("■ Done");
  for (const words of ["Full", "That did not work. Try again."]) {
    await press("Keep");
    assert.equal($(own(), "[role=alert]").textContent, words);
    assert.match($(own(), "p").textContent, /^For Kim, the caller goes on/);
  }
  noMicrophone();
});

test("without https, the dialog says how to get to a microphone", async () => {
  const { rename, own } = dialogOf("rename", { language: "de" });
  await rename("Kim");
  assert.match($(own(), "p").textContent, /^Für Kim sagt der Caller weiter, was jemand für Alex eingesprochen hat \(Stimme: Will\)/);
  assert.match($(own(), ".box").textContent, /mit https beginnt/);
});

test("a rename that changes nothing of what the caller says closes the dialog", async () => {
  // The same name in other letters, the profile of somebody else, a voice with the new name, and none with the old one.
  const both = [{ ...WILL, people: ["alex", "kim"] }];
  for (const [name, packs] of [["ALEX", [WILL]], ["lea", [WILL]], ["Kim", both], ["Kim", []]]) {
    const { dialog, rename, own } = dialogOf("rename", { packs });
    await rename(name);
    assert.deepEqual([dialog.open, own()], [false, null], name);
  }
});

test("a dialog that somebody has closed meanwhile stays closed", async () => {
  const { dialog, told, rename, open, own } = dialogOf("merge");
  dialog.close();
  let answer;
  told.packs = new Promise((resolve) => (answer = resolve));
  open("rename");
  await rename("Kim");
  assert.equal(dialog.open, true);
  dialog.close();
  answer({ packs: [WILL] });
  await settle();
  assert.deepEqual([dialog.open, own()], [false, null]);
});
