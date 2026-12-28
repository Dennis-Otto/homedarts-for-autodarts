/*
 * The button for the report of the evening (sports.py), on the scoreboard and on the players card:
 * from the good night on until the first dart of the next evening. The page behind it is a module of
 * its own (homedarts-broadcast.js), which a browser loads with the first tap on the button.
 */

import { callerAudio, callerVoice, sayWords, shippedUrl, silenceCaller } from "./caller-voice.js";
import { onCast } from "./page.js";
import { styles } from "./older-browsers.js";
import { showLoader } from "./showtime.js";
import { PAGE_COLOURS_CSS } from "./styles.js";
import { escapeHtml, fill, formatClock, language, learn, translate } from "./texts.js";

const BROADCAST_TOOLS = {
  callerAudio,
  callerVoice,
  escapeHtml,
  fill,
  formatClock,
  language,
  offers: hasBroadcast,
  pageColours: PAGE_COLOURS_CSS,
  sayWords,
  shippedUrl,
  silenceCaller,
  styles,
  translate,
};

export const loadBroadcast = showLoader(import.meta.url, undefined, "homedarts-broadcast.js", (made) => {
  const page = made.broadcasts(BROADCAST_TOOLS);
  learn(page.words);
  return page;
});

export const BROADCAST_CSS = `
  .report { flex: 1 0 auto; display: grid; }
  .report-open {
    display: flex; align-items: center; justify-content: center; gap: .6em; min-height: 56px; padding: 6px clamp(16px, 2.4cqi, 36px); border-radius: 16px;
    font: inherit; font-size: clamp(16px, 2cqi, 28px); font-weight: 800; line-height: 1.15; cursor: pointer; touch-action: manipulation;
    color: var(--ad-accent-text); border: 2px solid var(--ad-accent); background: none;
  }
  .report-open svg { flex: none; width: 1.4em; height: 1.4em; }
`;

// A microphone with what it sends.
const MICROPHONE =
  `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">` +
  `<rect x="9" y="3" width="6" height="10" rx="3" fill="currentColor" stroke="none"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M3 6v4M21 6v4"/></svg>`;

// In how many milliseconds there is a report, since how many as a number below 0, and null without one. Nobody taps a television or
// a stream, and a browser of before 2022 knows no dialog to open.
export function broadcastIn(card) {
  const offer = card._state("practice")?.attributes.broadcast;
  const from = Date.parse(offer?.from);
  if (Number.isNaN(from) || card.preview || card._overlay || onCast() || !window.HTMLDialogElement?.prototype.showModal) return null;
  return from - Date.now();
}

// Whether there is one now: a dart puts it off until nobody has thrown for so long again.
export function hasBroadcast(card) {
  const left = broadcastIn(card);
  return left !== null && left <= 0;
}

export function broadcastButton(card, look = "report-open") {
  const t = (key) => escapeHtml(card._t(key));
  return `<button type="button" class="${look}" data-broadcast data-focus="broadcast" aria-haspopup="dialog" title="${t("broadcast_open_hint")}">${MICROPHONE}<span>${t("broadcast_open")}</span></button>`;
}

export async function openBroadcast(card) {
  if (card._broadcast) return;
  const page = await loadBroadcast();
  if (page && card.isConnected && !card._broadcast) card._broadcast = page.open(card);
}
