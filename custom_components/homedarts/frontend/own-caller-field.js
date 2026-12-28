/*
 * The voice that a player has chosen for what they throw, in the dialog of the nickname: one of the voice packs that are in
 * the house, or that of the board (own_callers.py). As long as there is no pack, the dialog says nothing of it.
 */

import { callerSounds, voicePack } from "./caller.js";
import { callerVoice, playCall, resumeCaller, silenceCaller, soundContext, soundUrl } from "./caller-voice.js";
import { languageName } from "./shared-voices.js";
import { sign } from "./signs.js";
import { escapeHtml, fill, language, translate } from "./texts.js";

export const OWN_CALLER_CSS = `
  .own-caller { margin: 14px 0 0; padding: 10px 0 0; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, .3)); }
  .own-caller h3 { margin: 0 0 6px; font-size: 15px; }
  .own-caller-pick { display: flex; gap: 10px; align-items: end; }
  .own-caller-pick .manage-field { flex: 1; min-width: 0; margin-bottom: 4px; }
  .own-caller-pick select { width: 100%; }
  .own-caller-pick .action { flex: none; min-height: 44px; margin-bottom: 4px; }
  .own-caller-pick .action:disabled { opacity: .55; }
`;

// What a voice says to show how it sounds.
const HEARD_AS = [{ kind: "score", score: 180 }, { kind: "score", score: 26 }, { kind: "bust" }];

// The question for the voice of a player, after a change of it.
export const askOwnCaller = (card, player, change = {}) =>
  card._hass.callWS({ type: "homedarts/own_caller", device_id: card._deviceId, player, ...change });

// Plays a few calls of a pack, after the tap that browsers want for it. Whatever the caller says ends for it.
async function hear(card, pack) {
  const context = soundContext();
  resumeCaller();
  const { callWS } = card._hass;
  const voice = voicePack(await callWS({ type: "homedarts/voice_pack", pack }));
  if (!voice || !context) return;
  silenceCaller();
  const how = { round: callerVoice.round, context, fetch: (url) => card._hass.fetchWithAuth(url), even: true };
  for (const call of HEARD_AS) {
    const parts = callerSounds(call, (key) => voice.sounds.has(key), String) ?? [];
    if (parts.length) await playCall(parts.map(({ sound }) => ({ url: soundUrl(voice.sounds.get(sound)) })), "", how);
  }
}

// The part of the dialog about it, or null where there is nothing to choose. `change` takes a wish to the integration and
// gives what holds then, null where that didn't work.
export function ownCallerField(card, { told: first, shown, change }) {
  if (!first?.voices || !(first.voices.length || first.pack)) return null;
  const t = (key, values = {}) => fill(translate(card._hass, key), { name: shown, ...values });
  const part = document.createElement("div");
  part.className = "own-caller";
  part.setAttribute("role", "group");
  part.setAttribute("aria-labelledby", "own-caller-title");
  let now = first;
  const gone = () => now.pack && !now.voices.some(({ pack }) => pack === now.pack);
  const about = () => {
    if (gone()) return t("own_caller_gone", { voice: now.pack });
    const speaks = now.voices.find(({ pack }) => pack === now.pack)?.language;
    const other = speaks && speaks !== language(card._hass);
    return t("own_caller_about") + (other ? ` ${t("own_caller_language", { language: languageName(speaks, language(card._hass)) })}` : "");
  };
  const packs = [...first.voices.map(({ pack }) => pack), ...(gone() ? [first.pack] : [])];
  const options = packs.map((pack) => `<option value="${escapeHtml(pack)}">${escapeHtml(pack)}</option>`).join("");
  part.innerHTML =
    `<h3 id="own-caller-title">${escapeHtml(t("own_caller"))}</h3><p class="muted" aria-live="polite"></p>` +
    `<div class="own-caller-pick"><span class="manage-field"><select aria-labelledby="own-caller-title"><option value="">${escapeHtml(t("own_caller_none"))}</option>${options}</select></span>` +
    `<button type="button" class="action">${sign("play", true)} ${escapeHtml(t("voice_listen"))}</button></div>`;
  const [select, listen] = [part.querySelector("select"), part.querySelector("button")];
  const show = () => {
    select.value = now.pack;
    listen.disabled = !now.pack || gone();
    part.querySelector("p").textContent = about();
  };
  select.addEventListener("change", async () => {
    now = (await change({ pack: select.value })) ?? now;
    show();
  });
  listen.addEventListener("click", () => hear(card, now.pack).catch(() => {}));
  show();
  return part;
}
