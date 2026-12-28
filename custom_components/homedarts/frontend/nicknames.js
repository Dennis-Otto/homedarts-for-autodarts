/*
 * The nicknames of the players: below the name in the new game and on the scoreboard, with the
 * die that rolls another one and a small dialog for one of your own. What there is and who gets
 * which one, the integration says alone (nicknames.py).
 */

import { escapeHtml, fill, translate } from "./texts.js";
import { BIRTHDAY_CSS, birthdayField } from "./birthday-field.js";
import { OWN_CALLER_CSS, ownCallerField } from "./own-caller-field.js";
import { PHOTO_CSS, photoField } from "./photo-field.js";
import { dieHtml, rollDie } from "./bot-picker.js";

// As many characters as the integration keeps, see NICK_LENGTH in profiles.py.
const NICK_LENGTH = 32;

// The nicknames of these players, after a change of the one in a `seat`: { nickname, fresh } each, and of a guest, who
// has no name, also who it is for the integration. Whoever `had` one, by the rows of now, brings it along with that: the
// words themselves never go back, as only what somebody has just typed counts as typed.
export async function askNicknames(card, players, { had = [], ...change } = {}) {
  const names = players.map((name) => name || "");
  const question = { type: "homedarts/nicknames", device_id: card._deviceId, players: names, guests: guestsOf(players, had), ...change };
  const { players: nicks } = await card._hass.callWS(question);
  return nicks;
}

export const guestsOf = (players, had = []) => players.map((_, index) => had[index]?.guest ?? "");

// Who sits where in a new game, also of the guests.
export const seatsKey = ({ players, nicks }) => JSON.stringify([players, guestsOf(players, nicks)]);

// Whether the players of a question sit there still. A guest who was new then may be known by now.
export function sameSeats(asked, now) {
  const [before, here] = [asked, now].map(({ players, nicks }) => guestsOf(players, nicks));
  return JSON.stringify(asked.players) === JSON.stringify(now.players) && before.every((guest, index) => !guest || guest === here[index]);
}

export const quoted = (nickname, t) => fill(t("nick_quoted"), { nick: nickname });

// Below the row of a player: the die under the dart, and under the name the nickname, which opens the dialog. Nothing
// until the integration has answered, and with one that has no nicknames yet for ever.
export function nickedHtml(nick, index, who, { button, text, t }) {
  if (!nick) return "";
  const { nickname, pips } = nick;
  const [change, roll] = [text("nick_change", who), text("nick_roll", who)];
  return (
    button("nick-roll", index, dieHtml(pips), ` class="roll-die" aria-label="${roll}" title="${roll}"`) +
    button("nick", index, nickname ? escapeHtml(quoted(nickname, t)) : `+ ${text("nick")}`, ` class="nick${nickname ? "" : " none"}" aria-label="${change}${nickname ? `: ${escapeHtml(nickname)}` : ""}"`)
  );
}

// Below the name on the scoreboard; an empty line where only others have one, so that all scores stand side by side.
export const nickLine = (nickname, t) => `<span class="nick-line"><span>${nickname ? escapeHtml(quoted(nickname, t)) : "&nbsp;"}</span></span>`;

// How wide a character is in the fonts of a dashboard, as a part of their size and rather too much than too little:
// what is narrow, what is wide, small letters and digits, capitals, and everything else, such as an emoji.
const WIDTHS = [[/^[\sfijlrtI.,:;!|()[\]'’‘"“”„«»/-]$/u, 0.35], [/^[mwMW@%&…—]$/u, 0.95], [/^[\p{Ll}\p{N}]$/u, 0.57], [/^\p{Lu}$/u, 0.76]];
const OTHER = 1.4;
export const nickWidth = (text) =>
  Array.from(text.normalize("NFC")).reduce((width, one) => width + (WIDTHS.find(([kind]) => kind.test(one))?.[1] ?? OTHER), 0);

// The widths that tiles and columns know, each with the pixels that it needs in the smallest type that reads well.
const STEPS = [8, 10, 11, 12, 13, 14, 15, 16, 18, 20, 24, 32, 48];
const SMALLEST = 11;
const roomFor = (most) => most * SMALLEST;
// The class of tiles or columns whose longest nickname is so wide: none of them shows where it doesn't fit.
export const nickRoom = (width) => `nicks nicks-${STEPS.find((most) => width <= most)}`;

const withoutLine = (tiles) => `.scoreboard.full ${tiles} .sheet { --nicked: 0; } .scoreboard.full .players${tiles} .nick-line { display: none; }`;

export const NICK_CSS = `${BIRTHDAY_CSS}${OWN_CALLER_CSS}${PHOTO_CSS}
  .lobby-player .nick {
    max-width: calc(100% - 46px); min-height: 44px; margin-inline-start: -6px; padding: 6px 8px; border: 0; border-radius: 10px;
    background: none; color: var(--ad-muted-text); font-size: 15px; font-weight: 400; line-height: 1.2; text-align: start; overflow-wrap: anywhere;
  }
  .lobby-player .nick.none { color: var(--ad-accent-text); }
  .lobby .roll-die, .nick-entry .roll-die { display: inline-grid; place-items: center; border: 0; background: none; touch-action: manipulation; cursor: pointer; }
  .roll-die svg { width: 34px; height: 34px; }
  .nick-entry { display: grid; grid-template-columns: minmax(0, 1fr) 48px; gap: 6px; align-items: end; margin-bottom: 4px; }
  .nick-entry .manage-field { margin: 0; }
  .nick-entry input { width: 100%; }
  .nick-entry .roll-die { min-width: 48px; min-height: 44px; padding: 0; }
  .nick-fresh { display: flex; align-items: center; gap: 10px; min-height: 48px; font-size: 14px; cursor: pointer; }
  .nick-fresh input { width: 22px; height: 22px; margin: 0; accent-color: var(--ad-accent); }
  .nick-dialog { padding-bottom: 0; }
  .nick-dialog h2 { font-size: 22px; overflow-wrap: anywhere; }
  .nick-dialog h2:focus { outline: none; }
  .nick-dialog h3 { margin: 0 0 6px; font-size: 15px; }
  .nick-part { margin: 14px 0 0; padding: 10px 0 0; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, .3)); min-width: 0; }
  [data-place="photo"]:empty + .nick-part { margin: 0; padding: 0; border: 0; }
  /* It stays in sight below a dialog that is longer than the screen. */
  .nick-dialog form > .controls {
    position: sticky; z-index: 1; bottom: 0; flex-wrap: wrap; margin: 16px -20px 0; padding: 12px 20px 16px; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, .3));
    background: linear-gradient(var(--ad-card-fill), var(--ad-card-fill)), var(--primary-background-color, #fff);
  }
  .nick-dialog form > .controls .manage-error { flex: 1 0 100%; margin: 0; }
  .nick-dialog form > .controls .action { flex: 1; }
  .nick-line { display: block; container-type: inline-size; }
  .nick-line > span {
    display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 400; line-height: 1.3;
    font-size: clamp(${SMALLEST}px, min(100cqi / var(--nick, 12), .55em), 34px); color: var(--ad-muted-text);
  }
  ${STEPS.map((most) => `@container (max-width: ${roomFor(most) - 1}px) { .nicks-${most} .nick-line > span { display: none; } }`).join("\n  ")}
  /* On a full screen, a tile leaves the line out where its nickname doesn't fit, and where it would cost the points
     more than a tenth of their size, see --nicked in the scoreboard. Only the most that a tile may have is asked here:
     where a browser has no container queries, a question for the least would hold for the whole screen around it. */
  .scoreboard.full .nicks .sheet { --nicked: 1; }
  ${STEPS.map((most) => `@container (max-width: ${roomFor(most) - 1}px) { ${withoutLine(`.nicks-${most}`)} }`).join("\n  ")}
  @container (max-height: 159px) { ${withoutLine(".nicks")} }
`;

// The dialog of a player in a card: what they look like, what they want to be called, who says what they throw and when
// they celebrate. `change` takes a nickname to the integration and gives the one that is there now, and `birthday` does
// the same for the day that they celebrate, see birthday-field.js, and `voice` for the one that says what they throw, see
// own-caller-field.js, which only somebody with a name can have; `photo` is what photoWish says of them; `guest` is
// somebody whom it won't know next time, and `closed` hears that the dialog is gone.
export function openNickname(card, { shown, nick, guest, change, birthday, voice, photo, closed }) {
  if (card.shadowRoot.querySelector(".nick-dialog")) return;
  const t = (key) => translate(card._hass, key);
  const text = (key) => escapeHtml(fill(t(key), { name: shown }));
  const dialog = document.createElement("dialog");
  dialog.className = "manage-dialog nick-dialog";
  dialog.setAttribute("aria-labelledby", "nick-title");
  dialog.innerHTML =
    `<form method="dialog"><h2 id="nick-title" tabindex="-1">${escapeHtml(shown)}</h2><div data-place="photo"></div>` +
    `<div class="nick-part" role="group" aria-labelledby="nick-part"><h3 id="nick-part">${text("nick")}</h3><p class="muted">${text("nick_about")}</p>` +
    `<div class="nick-entry"><label class="manage-field"><span class="visually-hidden">${text("nick")}</span><input type="text" maxlength="${NICK_LENGTH}" autocomplete="off" enterkeyhint="done"></label>` +
    `<button type="button" class="roll-die" data-nick="roll" aria-label="${text("nick_roll")}" title="${text("nick_roll")}">${dieHtml()}</button></div>` +
    (guest ? "" : `<label class="nick-fresh"><input type="checkbox">${text("nick_fresh")}</label>`) +
    `<button type="button" class="action" data-nick="none">${text("nick_none")}</button></div><div data-place="caller"></div><div data-place="birthday"></div>` +
    `<div class="controls"><p class="manage-error" role="alert" hidden></p><button type="submit" class="action primary">${text("nick_done")}</button></div></form>`;
  card.shadowRoot.append(dialog);
  const [field, fresh] = [dialog.querySelector("input[type=text]"), dialog.querySelector("input[type=checkbox]")];
  let now = nick;
  const show = () => {
    field.value = now.nickname ?? "";
    if (fresh) fresh.checked = now.fresh;
  };
  // One wish at a time; what goes wrong stays in the dialog, with what was typed.
  const ask = async (does, wanted) => {
    dialog.inert = true;
    const error = dialog.querySelector(".manage-error");
    const answer = await does(wanted).catch(() => null);
    dialog.inert = false;
    error.hidden = Boolean(answer);
    error.textContent = answer ? "" : t("manage_failed");
    return answer;
  };
  const wish = async (wanted) => {
    const answer = dialog.inert ? null : await ask(change, wanted);
    if (!answer) return false;
    now = answer;
    show();
    return true;
  };
  dialog.addEventListener("click", async ({ target }) => {
    const action = target.closest("[data-nick]")?.dataset.nick;
    if (action === "roll" && (await wish({ roll: true }))) rollDie(dialog.querySelector(".roll-die"), field);
    if (action === "none") await wish({ words: "", fresh: false });
  });
  // One that somebody types is for good.
  field.addEventListener("input", () => {
    if (fresh) fresh.checked = false;
  });
  fresh?.addEventListener("change", () => wish({ fresh: fresh.checked }));
  dialog.querySelector("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const words = field.value.trim();
    if (words === (now.nickname ?? "") || (await wish({ words }))) dialog.close();
  });
  dialog.addEventListener("close", () => {
    dialog.remove();
    closed();
  });
  // What a part of the dialog shows, in its place: the photo, the nickname, the voice and the birthday, in this order.
  const put = (place, part) => part && dialog.querySelector(`[data-place="${place}"]`).append(part);
  // The integration has to tell these first. They come together, so that nothing moves below a finger.
  const more = async () => {
    const [chosen, born] = await Promise.all([voice, birthday].map((does) => does?.({}).catch(() => null)));
    put("caller", ownCallerField(card, { told: chosen, shown, change: (wanted) => ask(voice, wanted) }));
    put("birthday", birthdayField(card, { told: born, shown, guest, change: (wanted) => ask(birthday, wanted) }));
  };
  show();
  put("photo", photo && photoField(card, { dialog, shown, token: photo.token, change: (wanted) => ask(photo.change, wanted) }));
  field.addEventListener("focus", () => field.select());
  dialog.showModal();
  // The keyboard of a phone would cover the photo. A guest has none, and the nickname is what somebody came for.
  (photo ? dialog.querySelector("h2") : field).focus();
  more();
}

// Closes it without a change, where the card shows something else now, is drawn from the start or leaves the page. A
// browser tells of `close` only with the next picture that it draws, and a dialog that is out of the page tells nothing:
// so what has to end at once, such as the camera, hears `leave`.
export function closeNickname(card) {
  const dialog = card.shadowRoot.querySelector(".nick-dialog");
  dialog?.dispatchEvent(new CustomEvent("leave"));
  dialog?.close();
}
