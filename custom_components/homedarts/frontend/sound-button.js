/*
 * The button "Sound & show" of the scoreboard. The page behind it is a module of its own
 * (homedarts-sound.js), which a browser loads with the first tap on the button.
 */

import { callerAudio, switchSound } from "./caller-voice.js";
import { voicePackName } from "./caller.js";
import { SCOREBOARD_DEFAULTS } from "./entities.js";
import { gameState, gameView } from "./games.js";
import { loadLooks, wears } from "./looks.js";
import { chooseHere, layered, screenChoices } from "./moods.js";
import { styles } from "./older-browsers.js";
import { keepHere, keptHere, onCast, readColor } from "./page.js";
import { musicOf, sampleMusic, showConfig, showLoader } from "./showtime.js";
import { sign } from "./signs.js";
import { PAGE_COLOURS_CSS } from "./styles.js";
import { cssColor, documentation, escapeHtml, fill, language, learn, translate, worth } from "./texts.js";
import { RAGEBAIT, VoiceGap, WHY_CLOSED } from "./voice-gap.js";
import { VoiceMic } from "./voice-mic.js";
import { sampleContext } from "./voice-picker.js";

const SOUND_TOOLS = {
  RAGEBAIT,
  VoiceGap,
  VoiceMic,
  WHY_CLOSED,
  callerAudio,
  chooseHere,
  cssColor,
  defaults: SCOREBOARD_DEFAULTS,
  documentation,
  escapeHtml,
  fill,
  gameState,
  gameView,
  keepHere,
  keptHere,
  language,
  layered,
  loadLooks,
  musicOf,
  sampleMusic,
  pageColours: PAGE_COLOURS_CSS,
  readColor,
  sampleContext,
  screenChoices,
  showConfig,
  sign,
  styles,
  switchSound,
  translate,
  voicePackName,
  wears,
  worth,
};

export const loadSoundPage = showLoader(import.meta.url, undefined, "homedarts-sound.js", (made) => {
  const page = made.sounds(SOUND_TOOLS);
  learn(page.words);
  return page;
});

export const SOUND_BUTTON_CSS = `
  .sound-open {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 6px 12px; border-radius: 999px; cursor: pointer; touch-action: manipulation;
    font: inherit; font-size: clamp(12px, 1.5cqi, 18px); font-weight: 600; color: var(--ad-muted-text);
    border: 1px solid var(--ad-line, rgba(127,127,127,.4)); background: var(--ad-own-tile, none);
  }
  .sound-open svg { flex: none; width: 1.5em; height: 1.5em; }
  @media (any-pointer: coarse) { .sound-open { min-height: 40px; min-width: 44px; } }
  /* On a phone the picture alone: a speaker and a star say both. It stays in the title's row beside
     the button for full screen, so that the row below has no more in it than before. */
  @container (max-width: 560px) { .sound-open:not(.item) span { display: none; } }
  /* On one that lies down as well, so that the buttons stay in the title's row. */
  @media (max-height: 500px) and (max-width: 740px) and (orientation: landscape) { .sound-open:not(.item) span { display: none; } }
  @container (max-width: 430px) {
    .scoreboard:not(.only) > header:not(.keypad-switch):not(.with-menu) .sound-open {
      position: absolute; inset-block-start: 0; inset-inline-end: 52px; width: 44px; height: 44px; min-height: 0; padding: 0;
    }
    .scoreboard:not(.only) > header:not(.keypad-switch):not(.with-menu):has(.fullscreen-toggle[hidden]) .sound-open { inset-inline-end: 0; }
    .scoreboard:not(.only) > header:not(.keypad-switch):not(.with-menu):has(.sound-open):has(.fullscreen-toggle:not([hidden])) > .heading { padding-inline-end: 104px; }
  }
`;

// A speaker for what somebody hears, and a star for what somebody sees.
const PICTURE =
  `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">` +
  `<path d="M3 10v5h3.5l4.5 4V6L6.5 10Z" fill="currentColor"/><path d="M14 15.5a4 4 0 0 0 0-6"/>` +
  `<path d="M19 2.5l1.1 2.9 2.9 1.1-2.9 1.1L19 10.5l-1.1-2.9L15 6.5l2.9-1.1Z" fill="currentColor" stroke="none"/><path d="M17 18.5a8 8 0 0 0 2.3-4.5"/></svg>`;

// Nobody taps a television or a stream, a card that shows only the big moments has no room, and a
// browser of before 2022 knows no dialog to open.
// `item` is the class of an item in the menu, which shows its words on every screen.
export function soundButton(card, item = "") {
  const { sound_button: wanted, show_only: only } = card._config;
  if (wanted === false || only === true || card._overlay || onCast() || !window.HTMLDialogElement?.prototype.showModal) return "";
  const words = escapeHtml(card._t("sound_open"));
  return `<button type="button" class="sound-open${item}" aria-label="${words}" aria-haspopup="dialog" title="${escapeHtml(card._t("sound_open_hint"))}">${PICTURE}<span>${words}</span></button>`;
}

export async function openSound(card) {
  if (card.preview || card._sheet) return;
  const page = await loadSoundPage();
  if (page && card.isConnected && !card._sheet) card._sheet = page.open(card);
}
